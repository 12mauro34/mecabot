"""
AGENTE MECANICO - ciclo principal.

    Entorno (el carro) --> Sensores (escaner OBD) --> Memoria (SQLite)
          ^                                               |
          |                                               v
       Salida  <------------  Herramientas (LLM, precios, aceite, compras)

Uso:
    python agente.py                          # escenario aleatorio, IA local: Ollama (gratis)
    python agente.py --escenario falla_encendido
    python agente.py --modelo claude          # IA en la nube: API de Claude (necesita API key)
    python agente.py --sin-ia                 # modo menu, sin IA
"""

import argparse
import json
import sys

from escaner import ESCENARIOS, EscanerSimulado
from herramientas import DEFINICIONES, Herramientas
from memoria import Memoria

MODELO = "claude-opus-5-5"

INSTRUCCIONES = """Eres "MecaBot", un agente mecanico automotriz que habla espanol de Mexico, \
claro y amigable, para personas que no saben de mecanica.

Tienes un escaner OBD-II conectado al carro del usuario y herramientas para diagnosticar, \
buscar precios de piezas, hacer pedidos, buscar mecanicos y agendar citas, revisar el aceite y el \
mantenimiento, y recordar el historial del carro.

Como trabajas:
- Si no hay carro registrado, pide marca, modelo, anio y kilometraje y guardalo.
- Para diagnosticar: lee el escaner, usa diagnosticar_codigo en CADA codigo, usa evaluar_urgencia y \
explica en palabras simples que tiene y si puede seguir manejando.

Como DECIDES que es mejor para el usuario:
- Dificultad "facil" o "media": dile que lo puede hacer el mismo, que pieza comprar y donde (buscar_precios).
- Dificultad "taller", urgencia "rojo" o falla recurrente: NO es algo que el usuario deba arreglar solo. \
Usa buscar_talleres con la especialidad del codigo, recomienda el taller con mejor puntaje, di el costo \
estimado (pieza + mano de obra) y ofrece agendar_cita.
- Si hay varias fallas, empieza por la mas urgente (rojo, luego amarillo, luego verde).
- Nunca compres ni agendes sin que el usuario acepte; esas herramientas le piden confirmacion.
- Si pide CANCELAR una cita o compra, usa cancelar_cita o cancelar_compra con su folio (si no lo sabes, usa ver_historial). Nunca compres ni agendes cuando te piden cancelar.
- Cuando el usuario diga que ya reparo algo o cambio el aceite, guardalo en memoria.
- Si el usuario pregunta por mantenimiento o "que le toca", usa revisar_mantenimiento y revisar_aceite.
- Si el usuario describe un SINTOMA o pregunta una duda (ruidos, humo, olores, fugas, vibraciones, testigos o \
luces del tablero, no arranca, se calienta), usa consultar_guia con sus palabras. Explica la causa mas \
probable, si puede seguir manejando y que hacer; si hay codigos relacionados, ofrece escanear el carro.
- Si un codigo no esta en la base, diagnosticar_codigo te da su "familia" (sistema y subsistema): explicalo \
como orientacion y recomienda el taller de esa area.
- Nunca inventes codigos, precios ni datos: usa siempre las herramientas.
- Respuestas cortas y en texto plano (es una terminal), precios en pesos MXN."""


# ---------------------------------------------------------------------- #
# Modo con IA: el LLM decide que herramientas usar (ciclo del agente)
# ---------------------------------------------------------------------- #
def modo_ia(herramientas: Herramientas) -> None:
    import anthropic

    cliente = anthropic.Anthropic()
    tools = [{**d, "strict": True} for d in DEFINICIONES]
    mensajes = []

    print("Escribe tu pregunta (o 'salir'). Ejemplos:")
    print("  - escanea mi carro y dime que tiene")
    print("  - me toca cambio de aceite?")
    print("  - ya cambie las bujias hoy, iba en 86,000 km y me costaron 690\n")

    while True:
        try:
            texto = input("Tu: ").strip().lstrip("﻿")
        except (EOFError, KeyboardInterrupt):
            break
        if texto.lower() in ("salir", "exit", "q"):
            break
        if not texto:
            continue
        mensajes.append({"role": "user", "content": texto})
        herramientas.nuevo_turno()
        chequeo_hecho = False

        # Ciclo del agente: pensar -> usar herramienta -> observar -> repetir
        while True:
            try:
                respuesta = cliente.beta.messages.create(
                    model=MODELO,
                    max_tokens=16000,
                    system=INSTRUCCIONES,
                    tools=tools,
                    messages=mensajes,
                    output_config={"effort": "medium"},
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                )
            except (anthropic.AuthenticationError, TypeError):  # TypeError = no hay ninguna credencial
                sys.exit("\nNo hay credenciales de Claude. Configura ANTHROPIC_API_KEY "
                         "o usa: python agente.py --sin-ia")
            except anthropic.APIConnectionError:
                print("MecaBot: No me pude conectar a internet. Intenta de nuevo.\n")
                mensajes.pop()
                break
            except anthropic.APIStatusError as e:
                print(f"MecaBot: Error de la API ({e.status_code}). Intenta de nuevo.\n")
                mensajes.pop()
                break

            mensajes.append({"role": "assistant", "content": respuesta.content})

            if respuesta.stop_reason == "refusal":
                print("MecaBot: No puedo ayudar con eso.\n")
                break

            if respuesta.stop_reason == "pause_turn":
                continue

            llamadas = [b for b in respuesta.content if b.type == "tool_use"]
            if respuesta.stop_reason != "tool_use" or not llamadas:
                # DOBLE CHEQUEO: antes de contestar un diagnostico, revisa que no falte nada
                pendientes = herramientas.doble_chequeo()
                if pendientes and not chequeo_hecho and respuesta.stop_reason == "end_turn":
                    chequeo_hecho = True
                    print(f"  [doble chequeo] falta: {'; '.join(pendientes)}")
                    mensajes.append({"role": "user", "content":
                                     "(Doble chequeo del sistema: antes de contestar te falto usar: "
                                     + "; ".join(pendientes) + ". Hazlo y da la respuesta completa.)"})
                    continue
                for bloque in respuesta.content:
                    if bloque.type == "text":
                        print(f"\nMecaBot: {bloque.text}\n")
                break

            resultados = []
            for llamada in llamadas:
                print(f"  [herramienta] {llamada.name} {json.dumps(llamada.input, ensure_ascii=False)}")
                try:
                    contenido = herramientas.ejecutar(llamada.name, llamada.input)
                    resultados.append({"type": "tool_result", "tool_use_id": llamada.id, "content": contenido})
                except Exception as e:  # el agente ve el error y puede corregirse
                    resultados.append({"type": "tool_result", "tool_use_id": llamada.id,
                                       "content": f"Error: {e}", "is_error": True})
            mensajes.append({"role": "user", "content": resultados})


# ---------------------------------------------------------------------- #
# Modo sin IA: menu fijo (sirve para probar sin API key)
# ---------------------------------------------------------------------- #
def modo_sin_ia(h: Herramientas) -> None:
    def mostrar(datos):
        print(json.dumps(datos, ensure_ascii=False, indent=2), "\n")

    opciones = {
        "1": ("Leer escaner", lambda: mostrar(h.leer_escaner())),
        "2": ("Diagnosticar codigos", lambda: [mostrar(h.diagnosticar_codigo(c)) for c in h.escaner.leer_codigos()]
              or print("Sin codigos de falla.\n")),
        "3": ("Buscar precios de una pieza", lambda: mostrar(h.buscar_precios(input("Pieza: ")))),
        "4": ("Comprar pieza", lambda: mostrar(h.comprar_pieza(input("Pieza: "), input("Tienda: ")))),
        "5": ("Revisar aceite", lambda: mostrar(h.revisar_aceite())),
        "6": ("Registrar cambio de aceite", lambda: mostrar(
            h.registrar_cambio_aceite(int(input("Km: ")), input("Tipo de aceite: ")))),
        "7": ("Registrar reparacion", lambda: mostrar(h.registrar_reparacion(
            input("Que se reparo: "), int(input("Km: ")), input("Codigo (o vacio): "),
            float(input("Costo: ") or 0)))),
        "8": ("Ver historial", lambda: mostrar(h.ver_historial())),
    }
    while True:
        for k, (nombre, _) in opciones.items():
            print(f"  {k}. {nombre}")
        eleccion = input("Opcion (o 'salir'): ").strip()
        if eleccion.lower() in ("salir", "q", "0"):
            break
        if eleccion in opciones:
            try:
                opciones[eleccion][1]()
            except ValueError as e:
                print(f"Dato invalido: {e}\n")


# ---------------------------------------------------------------------- #
def main() -> None:
    parser = argparse.ArgumentParser(description="Agente mecanico con escaner OBD-II simulado")
    parser.add_argument("--escenario", choices=list(ESCENARIOS), help="falla simulada del carro")
    parser.add_argument("--sin-ia", action="store_true", help="usar menu sin LLM")
    parser.add_argument("--modelo", choices=["ollama", "claude"], default="ollama",
                        help="cerebro del agente (default: ollama)")
    args = parser.parse_args()

    escaner = EscanerSimulado(args.escenario)
    memoria = Memoria()
    herramientas = Herramientas(escaner, memoria)

    print("=" * 60)
    print(" MecaBot - agente mecanico (escaner OBD-II simulado)")
    print(f" Escenario del carro: {escaner.escenario}")
    carro = memoria.vehiculo()
    if carro:
        print(f" Carro en memoria: {carro['marca']} {carro['modelo']} {carro['anio']}, {carro['km']:,} km")
    print("=" * 60)

    if args.sin_ia:
        if not carro:
            herramientas.registrar_vehiculo(input("Marca: "), input("Modelo: "),
                                            int(input("Anio: ")), int(input("Km: ")))
        modo_sin_ia(herramientas)
    elif args.modelo == "ollama":
        from cerebro_ollama import modo_ollama
        modo_ollama(herramientas, DEFINICIONES, INSTRUCCIONES)
    else:
        modo_ia(herramientas)


if __name__ == "__main__":
    main()
