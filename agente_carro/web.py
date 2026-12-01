"""
INTERFAZ WEB de MecaBot: chat con el agente + historial del carro, en el navegador.

    python web.py
    python web.py --escenario electrico

Abre http://127.0.0.1:8000  (la API de RefaccionesMX sigue en el puerto 5050).

Como funciona:
  - El navegador manda tu mensaje a POST /api/mensaje.
  - El agente (el mismo ciclo que en la terminal) corre en un hilo aparte.
  - Cada paso ([herramienta], [API], [verificador], [doble chequeo], [bloqueado])
    se guarda como evento; la pagina los pide cada medio segundo (GET /api/eventos).
  - Si el agente quiere comprar o agendar, la pagina muestra botones Si / No
    y el agente espera tu respuesta (POST /api/confirmar).
"""

import argparse
import functools
import inspect
import os
import threading
import webbrowser
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

import tiendas
from agente import INSTRUCCIONES
from cerebro_ollama import MODELO, AgenteOllama, revisar_ollama
from datos import ACEITE_GENERICO, ACEITES
from escaner import ESCENARIOS, EscanerSimulado
from herramientas import DEFINICIONES, Herramientas
from memoria import Memoria

PUERTO = int(os.environ.get("WEB_PUERTO", "8000"))
CARPETA = Path(__file__).with_name("interfaz")
TIEMPO_PARA_CONFIRMAR = 600  # segundos que el agente espera tus botones Si / No

app = Flask(__name__, static_folder=None)


# ---------------------------------------------------------------------- #
# Estado compartido entre la pagina y el hilo del agente
# ---------------------------------------------------------------------- #
class Estado:
    def __init__(self):
        self.candado = threading.Lock()
        self.ocupado = False
        self.eventos: list[dict] = []           # pasos y respuestas del turno actual
        self.confirmacion: dict | None = None   # compra o cita esperando Si / No
        self.respuesta_confirmacion = False
        self.hay_respuesta = threading.Event()

    def agregar(self, tipo: str, texto: str, **extra) -> None:
        with self.candado:
            self.eventos.append({"tipo": tipo, "texto": texto, **extra})


estado = Estado()


def _con_candado(memoria: Memoria) -> Memoria:
    """La memoria (SQLite) se usa desde varios hilos: cada operacion pasa de una en una."""
    candado = threading.RLock()
    for nombre in dir(memoria):
        metodo = getattr(memoria, nombre)
        if nombre.startswith("_") or not inspect.ismethod(metodo):
            continue

        def envolver(f):
            @functools.wraps(f)
            def con_candado(*args, **kwargs):
                with candado:
                    return f(*args, **kwargs)
            return con_candado
        setattr(memoria, nombre, envolver(metodo))
    return memoria


def confirmar_en_web(titulo: str, detalle: str) -> bool:
    """Humano en el ciclo: la pagina muestra una tarjeta con botones y el agente espera."""
    estado.hay_respuesta.clear()
    estado.confirmacion = {"titulo": titulo, "detalle": detalle}
    estado.agregar("confirmacion", titulo, detalle=detalle)
    contesto = estado.hay_respuesta.wait(TIEMPO_PARA_CONFIRMAR)
    estado.confirmacion = None
    aceptado = contesto and estado.respuesta_confirmacion
    estado.agregar("confirmado" if aceptado else "cancelado", titulo)
    return aceptado


memoria = _con_candado(Memoria())
herramientas = Herramientas(EscanerSimulado(None), memoria)
herramientas.confirmar = confirmar_en_web
agente = AgenteOllama(herramientas, DEFINICIONES, INSTRUCCIONES,
                      avisar=lambda tipo, texto: estado.agregar("paso", texto, etiqueta=tipo))


def _turno(texto: str) -> None:
    try:
        respuesta = agente.responder(texto)
        estado.agregar("respuesta", respuesta, pasos=agente.pasos)
    except Exception as e:  # p. ej. Ollama cerrado
        estado.agregar("error", f"No pude contestar: {e}. Revisa que Ollama este abierto.")
    finally:
        estado.ocupado = False


# ---------------------------------------------------------------------- #
# Pagina
# ---------------------------------------------------------------------- #
@app.get("/")
def pagina():
    return send_from_directory(CARPETA, "index.html")


@app.get("/interfaz/<path:archivo>")
def archivos(archivo):
    return send_from_directory(CARPETA, archivo)


# ---------------------------------------------------------------------- #
# Chat
# ---------------------------------------------------------------------- #
@app.post("/api/mensaje")
def mensaje():
    texto = (request.get_json(silent=True) or {}).get("texto", "").strip()
    if not texto:
        return jsonify({"error": "Escribe algo"}), 400
    if estado.ocupado:
        return jsonify({"error": "MecaBot sigue pensando la respuesta anterior"}), 409
    estado.ocupado = True
    with estado.candado:
        estado.eventos = []
    threading.Thread(target=_turno, args=(texto,), daemon=True).start()
    return jsonify({"ok": True, "conversacion_id": agente.conversacion_id})


@app.get("/api/eventos")
def eventos():
    desde = request.args.get("desde", 0, type=int)
    with estado.candado:
        nuevos = estado.eventos[desde:]
    return jsonify({"eventos": nuevos, "ocupado": estado.ocupado, "confirmacion": estado.confirmacion,
                    "conversacion_id": agente.conversacion_id})


@app.post("/api/confirmar")
def confirmar():
    if estado.confirmacion is None:
        return jsonify({"error": "No hay nada que confirmar"}), 409
    estado.respuesta_confirmacion = bool((request.get_json(silent=True) or {}).get("acepto"))
    estado.hay_respuesta.set()
    return jsonify({"ok": True})


# ---------------------------------------------------------------------- #
# Conversaciones guardadas
# ---------------------------------------------------------------------- #
@app.get("/api/conversaciones")
def conversaciones():
    return jsonify({"conversaciones": memoria.conversaciones(), "actual": agente.conversacion_id})


@app.get("/api/conversaciones/<int:conversacion_id>")
def ver_conversacion(conversacion_id: int):
    return jsonify({"mensajes": memoria.mensajes(conversacion_id)})


@app.delete("/api/conversaciones/<int:conversacion_id>")
def borrar_conversacion(conversacion_id: int):
    if estado.ocupado:
        return jsonify({"error": "Espera a que MecaBot termine"}), 409
    memoria.borrar_conversacion(conversacion_id)
    era_la_actual = agente.conversacion_id == conversacion_id
    if era_la_actual:
        agente.nueva_conversacion()
    return jsonify({"ok": True, "era_la_actual": era_la_actual})


@app.post("/api/conversaciones/nueva")
def nueva_conversacion():
    if estado.ocupado:
        return jsonify({"error": "Espera a que MecaBot termine"}), 409
    agente.nueva_conversacion()
    return jsonify({"ok": True})


@app.post("/api/conversaciones/<int:conversacion_id>/abrir")
def abrir_conversacion(conversacion_id: int):
    """Abre una conversacion vieja; el agente la retoma con lo que se hablo."""
    if estado.ocupado:
        return jsonify({"error": "Espera a que MecaBot termine"}), 409
    return jsonify({"mensajes": agente.cargar_conversacion(conversacion_id), "actual": conversacion_id})


# ---------------------------------------------------------------------- #
# Historial del carro
# ---------------------------------------------------------------------- #
@app.get("/api/historial")
def historial():
    carro = memoria.vehiculo()
    aceite = ACEITES.get((carro["marca"].lower(), carro["modelo"].lower()), ACEITE_GENERICO) if carro else None
    return jsonify({
        "vehiculo": carro,
        "vehiculos": memoria.vehiculos(),
        "aceite_recomendado": aceite,
        "reparaciones": memoria.reparaciones(),
        "cambios_aceite": memoria.cambios_aceite(),
        "compras": memoria.compras(),
        "citas": memoria.citas(),
        "escenario": herramientas.escaner.escenario,
        "escenarios": list(ESCENARIOS),
        "modelo": MODELO,
        "ebay": tiendas.ebay_configurado(),
    })


@app.post("/api/cancelar")
def cancelar():
    """Boton 'Cancelar' de Mi carro (la pagina ya pidio confirmacion): cancela una cita o una compra."""
    if estado.ocupado:
        return jsonify({"error": "Espera a que MecaBot termine"}), 409
    datos = request.get_json(silent=True) or {}
    try:
        folio = int(datos.get("folio"))
    except (TypeError, ValueError):
        return jsonify({"error": "Falta el folio"}), 400
    if datos.get("tipo") == "cita":
        resultado = herramientas.cancelar_cita(folio, preguntar=False)
    elif datos.get("tipo") == "compra":
        resultado = herramientas.cancelar_compra(folio, preguntar=False)
    else:
        return jsonify({"error": "tipo debe ser 'cita' o 'compra'"}), 400
    return jsonify(resultado), (200 if resultado.get("ok") else 400)


@app.post("/api/vehiculo")
def cambiar_vehiculo():
    """Garaje: elige con que carro trabajar (id) o ninguno (null) para registrar otro.
    Empieza una conversacion nueva para que el agente no mezcle los carros."""
    if estado.ocupado:
        return jsonify({"error": "Espera a que MecaBot termine"}), 409
    vehiculo_id = (request.get_json(silent=True) or {}).get("id")
    try:
        memoria.activar_vehiculo(int(vehiculo_id) if vehiculo_id else None)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    agente.nueva_conversacion()
    return jsonify({"ok": True, "vehiculo": memoria.vehiculo()})


@app.post("/api/escenario")
def cambiar_escenario():
    """Cambia la falla simulada del carro (como conectar el escaner a otro carro)."""
    escenario = (request.get_json(silent=True) or {}).get("escenario")
    if escenario not in ESCENARIOS:
        return jsonify({"error": "Escenario desconocido", "escenarios": list(ESCENARIOS)}), 400
    if estado.ocupado:
        return jsonify({"error": "Espera a que MecaBot termine"}), 409
    herramientas.escaner = EscanerSimulado(escenario)
    return jsonify({"ok": True, "escenario": escenario})


# ---------------------------------------------------------------------- #
def main() -> None:
    parser = argparse.ArgumentParser(description="Interfaz web de MecaBot")
    parser.add_argument("--escenario", choices=list(ESCENARIOS), help="falla simulada del carro")
    parser.add_argument("--no-abrir", action="store_true", help="no abrir el navegador solo")
    args = parser.parse_args()

    revisar_ollama()
    herramientas.escaner = EscanerSimulado(args.escenario)
    tiendas.asegurar_tienda_local()  # API REST de refacciones y talleres (puerto 5050)

    url = f"http://127.0.0.1:{PUERTO}"
    print("=" * 60)
    print(f" MecaBot - interfaz web:  {url}")
    print(f" Escenario del carro: {herramientas.escaner.escenario}")
    print(" Cierra esta ventana (o Ctrl+C) para apagarla.")
    print("=" * 60)
    if not args.no_abrir:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    app.run(host="127.0.0.1", port=PUERTO, threaded=True)


if __name__ == "__main__":
    main()
