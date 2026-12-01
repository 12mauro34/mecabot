"""
API REST de servicios automotrices: "RefaccionesMX" (refacciones + talleres).

Es un servidor web (Flask) que funciona igual que la API de una tienda real:
el agente le hace peticiones HTTP y recibe JSON.

Endpoints:
    GET  /api/salud                      -> la tienda esta en linea?
    GET  /api/piezas?q=bujias            -> busca piezas (precio, vendedor, stock, envio)
    GET  /api/piezas/<sku>               -> detalle de una pieza
    POST /api/pedidos  {"sku": "..."}    -> hace un pedido (simulado)
    GET  /api/pedidos                    -> lista de pedidos
    GET  /api/talleres?especialidad=electrico  -> talleres con horarios libres
    POST /api/citas {"taller_id", "fecha_hora", "motivo"}  -> agenda una cita
    GET  /api/citas                      -> lista de citas
    POST /api/pedidos/<folio>/cancelar   -> cancela un pedido (regresa la pieza al stock)
    POST /api/citas/<folio>/cancelar     -> cancela una cita (libera el horario)

Puedes correrla sola y probarla en el navegador:
    python tienda_api.py
    http://localhost:5050/api/piezas?q=bujias
"""

import itertools
import os
import random
import threading
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from datos import CATALOGO, TALLERES

PUERTO = int(os.environ.get("TIENDA_PUERTO", "5050"))
app = Flask(__name__)
app.json.ensure_ascii = False

# Convierte el catalogo de datos.py en productos con SKU y stock
PRODUCTOS = {}
_prefijos = {}
for pieza, opciones in CATALOGO.items():
    palabras = pieza.upper().split()
    prefijo = palabras[0][:3] + "".join(p[0] for p in palabras[1:] if len(p) > 2)  # bujias -> BUJ
    while _prefijos.setdefault(prefijo, pieza) != pieza:  # dos piezas con el mismo prefijo
        prefijo += "X"
    for i, opcion in enumerate(opciones, start=1):
        sku = f"{prefijo}-{i:03d}"
        PRODUCTOS[sku] = {"sku": sku, "pieza": pieza, "marca": opcion["marca"], "vendedor": opcion["tienda"],
                          "precio_mxn": opcion["precio"], "envio": opcion["envio"],
                          "stock": random.Random(sku).randint(1, 12)}

PEDIDOS = []
_folios = itertools.count(1001)


def _normalizar(texto: str) -> str:
    return (texto.lower().replace("á", "a").replace("é", "e").replace("í", "i")
            .replace("ó", "o").replace("ú", "u").rstrip("s"))


@app.get("/api/salud")
def salud():
    return jsonify({"tienda": "RefaccionesMX", "estado": "en linea"})


@app.get("/api/piezas")
def buscar_piezas():
    q = _normalizar(request.args.get("q", ""))
    if not q:
        return jsonify({"error": "Falta el parametro q", "piezas_disponibles": sorted(CATALOGO)}), 400
    resultados = [p for p in PRODUCTOS.values()
                  if q in _normalizar(p["pieza"]) or _normalizar(p["pieza"]) in q]
    resultados.sort(key=lambda p: (p["stock"] == 0, p["precio_mxn"]))
    return jsonify({"consulta": q, "total": len(resultados), "resultados": resultados})


@app.get("/api/piezas/<sku>")
def detalle(sku):
    producto = PRODUCTOS.get(sku.upper())
    return (jsonify(producto), 200) if producto else (jsonify({"error": "SKU no existe"}), 404)


@app.post("/api/pedidos")
def crear_pedido():
    datos = request.get_json(silent=True) or {}
    producto = PRODUCTOS.get(str(datos.get("sku", "")).upper())
    if producto is None:
        return jsonify({"error": "SKU no existe"}), 404
    if producto["stock"] == 0:
        return jsonify({"error": "Sin stock", "sku": producto["sku"]}), 409
    producto["stock"] -= 1
    pedido = {"folio": next(_folios), "fecha": datetime.now().isoformat(timespec="seconds"),
              "sku": producto["sku"], "pieza": producto["pieza"], "marca": producto["marca"],
              "vendedor": producto["vendedor"], "total_mxn": producto["precio_mxn"], "envio": producto["envio"],
              "estado": "activo"}
    PEDIDOS.append(pedido)
    return jsonify(pedido), 201


@app.get("/api/pedidos")
def listar_pedidos():
    return jsonify(PEDIDOS)


@app.post("/api/pedidos/<int:folio>/cancelar")
def cancelar_pedido(folio: int):
    pedido = next((p for p in PEDIDOS if p["folio"] == folio), None)
    if pedido is None:
        return jsonify({"error": "Ese pedido no existe"}), 404
    if pedido["estado"] == "cancelado":
        return jsonify({"error": "Ese pedido ya estaba cancelado", **pedido}), 409
    pedido["estado"] = "cancelado"
    PRODUCTOS[pedido["sku"]]["stock"] += 1  # la pieza regresa al inventario
    return jsonify(pedido)


# ---------------------------------------------------------------------- #
# Talleres y citas
# ---------------------------------------------------------------------- #
CITAS = []
_folios_citas = itertools.count(5001)
HORAS = ["09:00", "11:00", "13:00", "16:00"]


def _horarios_libres(taller_id: str) -> list[str]:
    """Los proximos 3 dias habiles; algunos horarios ya estan ocupados."""
    libres, dia = [], datetime.now().date()
    azar = random.Random(taller_id + dia.isoformat())
    ocupados = {c["fecha_hora"] for c in CITAS if c["taller_id"] == taller_id and c["estado"] == "activa"}
    while len({h[:10] for h in libres}) < 3:
        dia += timedelta(days=1)
        if dia.weekday() == 6:  # domingo cerrado
            continue
        for hora in HORAS:
            fecha_hora = f"{dia.isoformat()} {hora}"
            if azar.random() > 0.4 and fecha_hora not in ocupados:
                libres.append(fecha_hora)
    return libres


@app.get("/api/talleres")
def buscar_talleres():
    especialidad = request.args.get("especialidad", "").lower().strip()
    talleres = [t for t in TALLERES if not especialidad or especialidad in t["especialidades"]]
    return jsonify({"especialidad": especialidad or "todas", "total": len(talleres),
                    "talleres": [{**t, "horarios_libres": _horarios_libres(t["id"])} for t in talleres]})


@app.post("/api/citas")
def crear_cita():
    datos = request.get_json(silent=True) or {}
    taller = next((t for t in TALLERES if t["id"] == str(datos.get("taller_id", "")).upper()), None)
    if taller is None:
        return jsonify({"error": "Taller no existe"}), 404
    fecha_hora = str(datos.get("fecha_hora", "")).strip()
    libres = _horarios_libres(taller["id"])
    if fecha_hora not in libres:
        return jsonify({"error": "Ese horario no esta disponible", "horarios_libres": libres}), 409
    cita = {"folio": next(_folios_citas), "taller_id": taller["id"], "taller": taller["nombre"],
            "telefono": taller["telefono"], "fecha_hora": fecha_hora, "motivo": datos.get("motivo", ""),
            "estado": "activa"}
    CITAS.append(cita)
    return jsonify(cita), 201


@app.get("/api/citas")
def listar_citas():
    return jsonify(CITAS)


@app.post("/api/citas/<int:folio>/cancelar")
def cancelar_cita(folio: int):
    cita = next((c for c in CITAS if c["folio"] == folio), None)
    if cita is None:
        return jsonify({"error": "Esa cita no existe"}), 404
    if cita["estado"] == "cancelada":
        return jsonify({"error": "Esa cita ya estaba cancelada", **cita}), 409
    cita["estado"] = "cancelada"  # el horario vuelve a quedar libre
    return jsonify(cita)


def iniciar_en_segundo_plano() -> None:
    """El agente arranca la tienda solo, en un hilo, para que no tengas que abrir otra terminal."""
    import logging
    from werkzeug.serving import make_server
    logging.getLogger("werkzeug").setLevel(logging.ERROR)  # que no ensucie el chat con cada peticion
    servidor = make_server("127.0.0.1", PUERTO, app)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()


if __name__ == "__main__":
    print(f"RefaccionesMX API en http://localhost:{PUERTO}/api/piezas?q=bujias")
    app.run(port=PUERTO)
