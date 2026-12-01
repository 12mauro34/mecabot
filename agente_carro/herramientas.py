"""
HERRAMIENTAS: las acciones que el agente (el LLM) puede decidir usar.

Cada herramienta tiene:
  1. Una funcion de Python que hace el trabajo.
  2. Una descripcion (schema) para que el LLM sepa cuando y como usarla.
"""

import json
import unicodedata

import tiendas
from conocimiento import buscar_en_guia, familia_codigo
from datos import ACEITE_GENERICO, ACEITES, CATALOGO, CODIGOS_OBD, MANTENIMIENTO, REPARACION
from escaner import EscanerSimulado
from memoria import Memoria

# Como dice la gente la pieza -> como se llama en el catalogo
ALIAS_PIEZAS = {"aceite": "aceite de motor", "aceite del motor": "aceite de motor", "filtro": "filtro de aceite",
                "bujia": "bujias", "bobina": "bobina de encendido", "maf": "sensor MAF",
                "sensor de oxigeno": "sensor de oxigeno", "catalizador": "convertidor catalitico",
                "tapon": "tapon de gasolina", "acumulador": "bateria", "balata": "balatas",
                "frenos": "balatas", "ciguenal": "sensor de ciguenal", "anticongelante": "anticongelante",
                "refrigerante": "anticongelante", "acelerador": "cuerpo de aceleracion"}


def _normalizar(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


def pieza_mencionada(texto: str) -> str | None:
    """Encuentra que pieza del catalogo menciona el usuario (ej. 'el filtro para mi jetta' -> filtro de aceite)."""
    texto = _normalizar(texto)
    for nombre in sorted(CATALOGO, key=len, reverse=True):  # primero las mas especificas
        if _normalizar(nombre) in texto:
            return nombre
    for alias, nombre in sorted(ALIAS_PIEZAS.items(), key=lambda a: len(a[0]), reverse=True):
        if alias in texto:
            return nombre
    return None


def confirmar_en_terminal(titulo: str, detalle: str) -> bool:
    """Humano en el ciclo (modo terminal): pregunta s/n antes de comprar o agendar."""
    print(f"\n  [?] {titulo}\n      {detalle}")
    return input("      Confirmas? (s/n): ").strip().lower() in ("s", "si", "sí", "y", "yes")


class Herramientas:
    def __init__(self, escaner: EscanerSimulado, memoria: Memoria):
        self.escaner = escaner
        self.memoria = memoria
        self.usadas_en_turno: list[tuple[str, dict]] = []  # para el doble chequeo
        # Quien confirma compras y citas: la terminal (s/n) o la interfaz web (botones Si / No)
        self.confirmar = confirmar_en_terminal

    def nuevo_turno(self) -> None:
        self.usadas_en_turno = []

    # ------------------------------------------------------------------ #
    # Sensores
    # ------------------------------------------------------------------ #
    def leer_escaner(self) -> dict:
        return {
            "codigos_falla": self.escaner.leer_codigos(),
            "datos_en_vivo": self.escaner.leer_datos_en_vivo(),
        }

    def borrar_codigos(self) -> dict:
        self.escaner.borrar_codigos()
        return {"ok": True, "mensaje": "Codigos borrados; el check engine se apago."}

    # ------------------------------------------------------------------ #
    # Diagnostico
    # ------------------------------------------------------------------ #
    def diagnosticar_codigo(self, codigo: str) -> dict:
        info = CODIGOS_OBD.get(codigo.upper())
        if info is None:
            # No esta en la base: se explica por su estructura (letra = sistema, numeros = subsistema)
            familia = familia_codigo(codigo)
            return {"codigo": codigo.upper(), "encontrado": False, "familia": familia,
                    "nota": ("No esta en la base local. Explica de que sistema es segun 'familia', di que es una "
                             "orientacion y recomienda revisarlo en un taller de esa area."
                             if familia else "Ese no parece un codigo OBD-II valido (ej. P0300). Pidelo otra vez.")}
        # Revisa la memoria: ya se reparo antes este mismo codigo?
        previas = [r for r in self.memoria.reparaciones() if r["codigo"] == codigo.upper()]
        reparacion = REPARACION.get(codigo.upper(), {})
        decision = {
            "facil": "Lo puedes arreglar tu.",
            "media": "Lo puedes hacer tu con herramienta basica; si no te animas, ve al taller.",
            "taller": "Necesita mecanico: busca talleres con buscar_talleres.",
        }.get(reparacion.get("dificultad"), "")
        return {"codigo": codigo.upper(), "encontrado": True, **info, **reparacion,
                "decision": decision, "reparaciones_previas": previas,
                "falla_recurrente": bool(previas)}

    # ------------------------------------------------------------------ #
    # Decisiones: urgencia, mecanico, mantenimiento
    # ------------------------------------------------------------------ #
    def evaluar_urgencia(self) -> dict:
        """Semaforo: puedo seguir manejando? y que reparar primero."""
        codigos = self.escaner.leer_codigos()
        datos = self.escaner.leer_datos_en_vivo()
        orden = {"rojo": 0, "amarillo": 1, "verde": 2}
        problemas = [{"codigo": c, "urgencia": REPARACION.get(c, {}).get("urgencia", "amarillo"),
                      "descripcion": CODIGOS_OBD.get(c, {}).get("descripcion", "desconocido")} for c in codigos]
        if datos["temp_motor_c"] >= 105:
            problemas.append({"codigo": "SENSOR", "urgencia": "rojo",
                              "descripcion": f"Motor sobrecalentado ({datos['temp_motor_c']} C)"})
        if datos["voltaje_bateria"] < 12.0:
            problemas.append({"codigo": "SENSOR", "urgencia": "amarillo",
                              "descripcion": f"Voltaje bajo ({datos['voltaje_bateria']} V): podria no arrancar"})
        problemas.sort(key=lambda p: orden[p["urgencia"]])
        semaforo = problemas[0]["urgencia"] if problemas else "verde"
        return {
            "semaforo": semaforo,
            "puede_manejar": {"verde": "Si, normal.",
                              "amarillo": "Si, pero repara pronto y evita viajes largos.",
                              "rojo": "No. Solo lo indispensable (o grua) hasta repararlo."}[semaforo],
            "reparar_en_este_orden": problemas,
        }

    def buscar_talleres(self, especialidad: str, codigo: str) -> dict:
        """Consulta la API de talleres y elige el mejor (calificacion, precio, distancia)."""
        try:
            respuesta = tiendas.buscar_talleres_api(especialidad)
        except tiendas.requests.RequestException as e:
            return {"error": f"La API de talleres no respondio: {e}"}
        if "error" in respuesta:
            return respuesta
        horas = REPARACION.get(codigo.upper(), {}).get("horas_mano_obra")
        talleres = []
        for t in respuesta.get("talleres", []):
            # Puntaje: buena calificacion, barato y cerca = mejor
            puntaje = t["calificacion"] * 2 - t["precio_hora"] / 200 - t["distancia_km"] / 5
            talleres.append({"id": t["id"], "nombre": t["nombre"], "calificacion": t["calificacion"],
                             "precio_hora": t["precio_hora"], "distancia_km": t["distancia_km"],
                             "telefono": t["telefono"],
                             "mano_obra_estimada": round(horas * t["precio_hora"]) if horas else None,
                             "proximos_horarios": t["horarios_libres"][:3], "_puntaje": puntaje})
        if not talleres:
            return {"especialidad": especialidad, "talleres": [],
                    "nota": "No hay talleres de esa especialidad; prueba con 'general'."}
        talleres.sort(key=lambda t: t["_puntaje"], reverse=True)
        for t in talleres:
            del t["_puntaje"]
        return {"especialidad": especialidad, "recomendado": talleres[0], "otras_opciones": talleres[1:3],
                "criterio": "Mejor equilibrio entre calificacion, precio por hora y distancia."}

    def agendar_cita(self, taller_id: str, fecha_hora: str, motivo: str) -> dict:
        """Agenda la cita por la API. Siempre pide confirmacion al humano antes."""
        if not self.confirmar(f"El agente quiere agendar una cita en el taller {taller_id} el {fecha_hora}",
                              f"Motivo: {motivo}"):
            return {"ok": False, "cancelado_por_usuario": True}
        try:
            cita = tiendas.crear_cita_api(taller_id, fecha_hora, motivo)
        except tiendas.requests.RequestException as e:
            return {"ok": False, "error": f"La API de talleres no respondio: {e}"}
        if cita["ok"]:
            self.memoria.registrar_cita(cita["folio"], cita["taller"], cita["telefono"],
                                        cita["fecha_hora"], cita["motivo"])
        return cita

    def consultar_guia(self, pregunta: str) -> dict:
        """Dudas del cliente: sintomas, ruidos, humo, olores, fugas y testigos del tablero."""
        coincidencias = buscar_en_guia(pregunta)
        if not coincidencias:
            return {"encontrado": False,
                    "nota": "No hay una entrada en la guia. Contesta con conocimiento general de mecanica, "
                            "di que es una orientacion y sugiere escanear el carro o ir a un taller."}
        return {"encontrado": True, "posibles_explicaciones": coincidencias,
                "como_responder": "Explica en palabras simples la primera opcion, di si puede seguir manejando "
                                  "(urgencia), que puede revisar el mismo y cuando ir al taller. Si hay codigos "
                                  "relacionados, ofrece escanear el carro."}

    # ------------------------------------------------------------------ #
    # Cancelar compras y citas (humano en el ciclo: siempre se confirma)
    # ------------------------------------------------------------------ #
    def cancelar_compra(self, folio: int, preguntar: bool = True) -> dict:
        activas = [c for c in self.memoria.compras() if c["estado"] == "activa" and c["folio"]]
        compra = next((c for c in activas if c["folio"] == folio), None)
        if compra is None:
            return {"ok": False, "error": f"No hay una compra activa con folio {folio}.",
                    "compras_activas": [{"folio": c["folio"], "pieza": c["pieza"], "tienda": c["tienda"]}
                                        for c in activas]}
        if preguntar and not self.confirmar(f"El agente quiere CANCELAR la compra {folio}: {compra['pieza']} - "
                                            f"{compra['marca']}", f"{compra['tienda']} por ${compra['precio']:,.0f} MXN"):
            return {"ok": False, "cancelado_por_usuario": True, "nota": "La compra sigue activa."}
        return self._cancelar_en_api("compra", folio, tiendas.cancelar_pedido_api, self.memoria.cancelar_compra)

    def cancelar_cita(self, folio: int, preguntar: bool = True) -> dict:
        activas = [c for c in self.memoria.citas() if c["estado"] == "activa"]
        cita = next((c for c in activas if c["folio"] == folio), None)
        if cita is None:
            return {"ok": False, "error": f"No hay una cita activa con folio {folio}.",
                    "citas_activas": [{"folio": c["folio"], "taller": c["taller"], "fecha_hora": c["fecha_hora"]}
                                      for c in activas]}
        if preguntar and not self.confirmar(f"El agente quiere CANCELAR la cita {folio} en {cita['taller']}",
                                            f"{cita['fecha_hora']} - {cita['motivo']}"):
            return {"ok": False, "cancelado_por_usuario": True, "nota": "La cita sigue activa."}
        return self._cancelar_en_api("cita", folio, tiendas.cancelar_cita_api, self.memoria.cancelar_cita)

    def _cancelar_en_api(self, que: str, folio: int, api, en_memoria) -> dict:
        try:
            respuesta = api(folio)
        except tiendas.requests.RequestException as e:
            return {"ok": False, "error": f"La API de RefaccionesMX no respondio: {e}"}
        nota = ""
        if respuesta.get("http") == 404:  # la API se reinicio y ya no lo tiene: igual se cancela en la memoria
            nota = "La tienda ya no tenia ese folio (se reinicio); se marco como cancelada en tu historial."
        elif not respuesta.get("ok") and respuesta.get("http") != 409:
            return {"ok": False, "error": respuesta.get("error", "No se pudo cancelar")}
        en_memoria(folio)
        return {"ok": True, "cancelada": que, "folio": folio, **({"nota": nota} if nota else {})}

    def revisar_mantenimiento(self) -> dict:
        """Que servicios le tocan al carro segun su kilometraje e historial."""
        carro = self.memoria.vehiculo()
        if carro is None:
            return {"error": "No hay carro registrado."}
        reparaciones = self.memoria.reparaciones()
        servicios = []
        for s in MANTENIMIENTO:
            hechos = [r for r in reparaciones
                      if any(p in r["descripcion"].lower() for p in s["palabras"])]
            if hechos:
                ultimo_km = max(r["km"] for r in hechos)
                faltan = s["cada_km"] - (carro["km"] - ultimo_km)
                estado = "TOCA" if faltan <= 0 else ("pronto" if faltan <= 3000 else "bien")
                servicios.append({"servicio": s["servicio"], "cada_km": s["cada_km"],
                                  "ultimo_registrado_km": ultimo_km, "faltan_km": faltan, "estado": estado})
            elif carro["km"] >= s["cada_km"]:
                servicios.append({"servicio": s["servicio"], "cada_km": s["cada_km"], "estado": "sin registro",
                                  "nota": "No hay registro; si no sabes cuando se hizo, conviene revisarlo."})
        pendientes = [s for s in servicios if s["estado"] in ("TOCA", "pronto", "sin registro")]
        return {"carro": carro, "pendientes": pendientes,
                "al_dia": [s["servicio"] for s in servicios if s["estado"] == "bien"],
                "aceite": "Usa revisar_aceite para el cambio de aceite."}

    # ------------------------------------------------------------------ #
    # Doble chequeo (lo llama el CODIGO del agente, no el modelo)
    # ------------------------------------------------------------------ #
    def doble_chequeo(self) -> list[str]:
        """Revisa que no falte nada antes de que el agente conteste un diagnostico."""
        return [texto for texto, _, _ in self.pendientes()]

    def pendientes(self) -> list[tuple[str, str, dict]]:
        """Lo que falto en un diagnostico: (explicacion, herramienta, argumentos) para poder completarlo."""
        usadas = {nombre for nombre, _ in self.usadas_en_turno}
        if "leer_escaner" not in usadas:
            return []  # este turno no fue un diagnostico
        codigos = self.escaner.leer_codigos()
        if not codigos:
            return []
        faltantes = []
        diagnosticados = {str(a.get("codigo", "")).upper()
                          for n, a in self.usadas_en_turno if n == "diagnosticar_codigo"}
        for c in codigos:
            if c not in diagnosticados:
                faltantes.append((f"diagnosticar_codigo para {c}", "diagnosticar_codigo", {"codigo": c}))
        if "evaluar_urgencia" not in usadas:
            faltantes.append(("evaluar_urgencia (decir si puede seguir manejando)", "evaluar_urgencia", {}))
        necesita_taller = [c for c in codigos if REPARACION.get(c, {}).get("dificultad") == "taller"
                           or REPARACION.get(c, {}).get("urgencia") == "rojo"]
        if necesita_taller and "buscar_talleres" not in usadas:
            c = necesita_taller[0]
            especialidad = REPARACION[c]["especialidad"]
            faltantes.append((f"buscar_talleres con especialidad '{especialidad}' y codigo '{c}' (necesita mecanico)",
                              "buscar_talleres", {"especialidad": especialidad, "codigo": c}))
        if "buscar_precios" not in usadas:
            pieza = next((CODIGOS_OBD[c]["piezas"][0] for c in codigos
                          if c in CODIGOS_OBD and CODIGOS_OBD[c].get("piezas")), None)
            if pieza:
                faltantes.append((f"buscar_precios de la pieza principal ({pieza})", "buscar_precios",
                                  {"pieza": pieza}))
        return faltantes

    # ------------------------------------------------------------------ #
    # Precios y compras
    # ------------------------------------------------------------------ #
    def _piezas_tienda(self, pieza: str) -> list[dict]:
        """Consulta la API de RefaccionesMX y regresa solo lo que tiene stock."""
        tiendas.asegurar_tienda_local()
        respuesta = tiendas.buscar_tienda_local(pieza)
        return [p for p in respuesta.get("resultados", []) if p["stock"] > 0]

    def buscar_precios(self, pieza: str) -> dict:
        """Busca la pieza en dos APIs: RefaccionesMX (local) y eBay (precios reales)."""
        pieza = pieza_mencionada(pieza) or pieza
        try:
            locales = self._piezas_tienda(pieza)
        except tiendas.requests.RequestException as e:
            return {"pieza": pieza, "error": f"La API de RefaccionesMX no respondio: {e}"}
        if not locales:
            # La tienda local no la tiene: se busca solo en eBay (ej. parabrisas, llantas, frenos)
            ebay = tiendas.buscar_ebay(pieza, self.memoria.vehiculo())
            return {"pieza": pieza, "refaccionesmx": "RefaccionesMX no vende esta pieza.", "ebay": ebay,
                    "como_responder": ("Di que RefaccionesMX no la vende y muestra los resultados de eBay "
                                       "(titulo, precio en pesos aprox. y link)." if ebay.get("resultados") else
                                       "Di que no se encontro en RefaccionesMX ni en eBay.")}
        # Si la busqueda trajo varias piezas (ej. 'aceite'), se queda con la que se pidio
        nombre = next((p["pieza"] for p in locales if p["pieza"] == pieza), locales[0]["pieza"])
        locales = [p for p in locales if p["pieza"] == nombre]
        ofertas = [{"vendedor": p["vendedor"], "marca": p["marca"], "precio_mxn": p["precio_mxn"],
                    "envio": p["envio"], "sku": p["sku"]} for p in locales]
        ebay = tiendas.buscar_ebay(nombre, self.memoria.vehiculo())
        return {
            "pieza": locales[0]["pieza"],
            "encontrada": True,
            "refaccionesmx": {"ofertas": ofertas, "mas_barata": ofertas[0]},
            "ebay": ebay,
            "como_responder": ("Copia los datos tal cual, sin inventar nada: RefaccionesMX NO tiene links "
                               "(es la API local) y el envio/instalacion es el de cada oferta. "
                               "Muestra las ofertas de RefaccionesMX Y TAMBIEN los resultados de eBay "
                               "(titulo, precio en pesos aprox. y link), y di cual conviene mas."
                               if ebay.get("resultados") else
                               "Muestra las ofertas de RefaccionesMX. eBay no dio resultados: dilo en una linea."),
        }

    def comprar_pieza(self, pieza: str, tienda: str) -> dict:
        """Hace el pedido en la API de RefaccionesMX. Siempre pide confirmacion al humano antes."""
        if "ebay" in tienda.lower():
            return {"ok": False, "nota": "Las compras de eBay se hacen en su pagina; dale al usuario el link."}
        try:
            locales = self._piezas_tienda(pieza)
        except tiendas.requests.RequestException as e:
            return {"ok": False, "error": f"La API de RefaccionesMX no respondio: {e}"}
        if not locales:
            return {"ok": False, "error": f"No hay '{pieza}' con stock."}
        opcion = next((p for p in locales if tienda.lower() in p["vendedor"].lower()
                       or p["vendedor"].lower() in tienda.lower()), None)
        if opcion is None:
            return {"ok": False, "error": f"'{tienda}' no vende {locales[0]['pieza']}.",
                    "vendedores": [p["vendedor"] for p in locales]}

        # Humano en el ciclo: el agente NO compra sin permiso.
        if not self.confirmar(f"El agente quiere comprar: {opcion['pieza']} - {opcion['marca']}",
                              f"{opcion['vendedor']} por ${opcion['precio_mxn']:,} MXN ({opcion['envio']})"):
            return {"ok": False, "cancelado_por_usuario": True}

        pedido = tiendas.pedir_tienda_local(opcion["sku"])  # POST /api/pedidos
        if not pedido["ok"]:
            return pedido
        self.memoria.registrar_compra(opcion["pieza"], opcion["marca"], opcion["vendedor"], opcion["precio_mxn"],
                                      pedido.get("folio"))
        return {"ok": True, "pedido": pedido}

    # ------------------------------------------------------------------ #
    # Aceite
    # ------------------------------------------------------------------ #
    def revisar_aceite(self) -> dict:
        carro = self.memoria.vehiculo()
        if carro is None:
            return {"error": "No hay carro registrado. Pide marca, modelo, anio y km y usa registrar_vehiculo."}
        spec = ACEITES.get((carro["marca"].lower(), carro["modelo"].lower()), ACEITE_GENERICO)
        ultimo = self.memoria.ultimo_cambio_aceite()
        if ultimo:
            km_desde = carro["km"] - ultimo["km"]
            faltan = spec["cada_km"] - km_desde
            estado = "TOCA CAMBIO" if faltan <= 0 else ("pronto" if faltan < 1500 else "bien")
        else:
            km_desde, faltan, estado = None, None, "sin registro de cambios anteriores"
        return {
            "carro": carro,
            "aceite_recomendado": spec,
            "ultimo_cambio": ultimo,
            "km_desde_ultimo_cambio": km_desde,
            "km_para_siguiente": faltan,
            "estado": estado,
            "donde_comprar_aceite": self._ofertas_cortas("aceite de motor"),
            "donde_comprar_filtro": self._ofertas_cortas("filtro de aceite"),
        }

    def _ofertas_cortas(self, pieza: str) -> list[dict] | str:
        try:
            return [{"vendedor": p["vendedor"], "marca": p["marca"], "precio_mxn": p["precio_mxn"]}
                    for p in self._piezas_tienda(pieza)]
        except tiendas.requests.RequestException:
            return "La API de RefaccionesMX no respondio."

    def registrar_cambio_aceite(self, km: int, tipo_aceite: str) -> dict:
        self.memoria.registrar_cambio_aceite(km, tipo_aceite)
        self.memoria.actualizar_km(km)
        return {"ok": True}

    # ------------------------------------------------------------------ #
    # Memoria
    # ------------------------------------------------------------------ #
    def registrar_vehiculo(self, marca: str, modelo: str, anio: int, km: int) -> dict:
        self.memoria.guardar_vehiculo(marca, modelo, anio, km)
        return {"ok": True, "vehiculo": self.memoria.vehiculo()}

    def registrar_reparacion(self, descripcion: str, km: int, codigo: str = "", costo: float = 0) -> dict:
        self.memoria.registrar_reparacion(descripcion, km, codigo.upper(), costo)
        self.memoria.actualizar_km(km)
        return {"ok": True}

    def ver_historial(self) -> dict:
        return {
            "vehiculo": self.memoria.vehiculo(),
            "reparaciones": self.memoria.reparaciones(),
            "ultimo_cambio_aceite": self.memoria.ultimo_cambio_aceite(),
            "compras": self.memoria.compras(),
            "citas_con_mecanico": self.memoria.citas(),
        }

    # ------------------------------------------------------------------ #
    # Ejecutor: el agente pide una herramienta por nombre
    # ------------------------------------------------------------------ #
    def ejecutar(self, nombre: str, argumentos: dict) -> str:
        if nombre not in NOMBRES_HERRAMIENTAS:  # el modelo solo puede usar las herramientas declaradas
            raise ValueError(f"Herramienta desconocida: {nombre}")
        resultado = getattr(self, nombre)(**argumentos)
        self.usadas_en_turno.append((nombre, argumentos))
        return json.dumps(resultado, ensure_ascii=False)


# ---------------------------------------------------------------------- #
# Descripcion de las herramientas para el LLM (JSON Schema)
# ---------------------------------------------------------------------- #
def _schema(propiedades: dict, requeridos: list[str]) -> dict:
    return {"type": "object", "properties": propiedades, "required": requeridos,
            "additionalProperties": False}


DEFINICIONES = [
    {
        "name": "leer_escaner",
        "description": "Lee el escaner OBD-II conectado al carro: codigos de falla y datos en vivo "
                       "(RPM, temperatura, voltaje). Usala al empezar un diagnostico.",
        "input_schema": _schema({}, []),
    },
    {
        "name": "diagnosticar_codigo",
        "description": "Explica un codigo de falla OBD-II: que significa, gravedad, causas probables, "
                       "piezas relacionadas y si ya se reparo antes segun la memoria.",
        "input_schema": _schema({"codigo": {"type": "string", "description": "Ej. P0301"}}, ["codigo"]),
    },
    {
        "name": "buscar_precios",
        "description": "Busca una pieza en las APIs de tiendas: RefaccionesMX (varios vendedores, precios en "
                       "MXN, se puede comprar) y eBay (precios reales en USD con link). Usala para sugerir "
                       "donde comprar.",
        "input_schema": _schema({"pieza": {"type": "string", "description": "Ej. bujias, bateria"}}, ["pieza"]),
    },
    {
        "name": "comprar_pieza",
        "description": "Hace un pedido en la API de RefaccionesMX con el vendedor indicado. El usuario debe "
                       "confirmar en la terminal; si cancela, respetalo.",
        "input_schema": _schema({"pieza": {"type": "string"},
                                 "tienda": {"type": "string", "description": "Nombre del vendedor, ej. AutoZone"}},
                                ["pieza", "tienda"]),
    },
    {
        "name": "revisar_aceite",
        "description": "Revisa si toca cambio de aceite: tipo y litros recomendados para el carro, km desde "
                       "el ultimo cambio y donde comprar aceite y filtro con precios.",
        "input_schema": _schema({}, []),
    },
    {
        "name": "registrar_cambio_aceite",
        "description": "Guarda en memoria que se hizo un cambio de aceite.",
        "input_schema": _schema({"km": {"type": "integer"}, "tipo_aceite": {"type": "string"}},
                                ["km", "tipo_aceite"]),
    },
    {
        "name": "registrar_vehiculo",
        "description": "Guarda o actualiza los datos del carro del usuario.",
        "input_schema": _schema({"marca": {"type": "string"}, "modelo": {"type": "string"},
                                 "anio": {"type": "integer"}, "km": {"type": "integer"}},
                                ["marca", "modelo", "anio", "km"]),
    },
    {
        "name": "registrar_reparacion",
        "description": "Guarda en memoria una reparacion ya hecha (para recordarla despues).",
        "input_schema": _schema({"descripcion": {"type": "string"}, "km": {"type": "integer"},
                                 "codigo": {"type": "string", "description": "Codigo OBD que resolvio, o vacio"},
                                 "costo": {"type": "number"}},
                                ["descripcion", "km", "codigo", "costo"]),
    },
    {
        "name": "ver_historial",
        "description": "Muestra todo lo que el agente recuerda: carro, reparaciones, aceite y compras.",
        "input_schema": _schema({}, []),
    },
    {
        "name": "borrar_codigos",
        "description": "Borra los codigos de falla del carro (apaga el check engine). Solo despues de una "
                       "reparacion y si el usuario lo pide.",
        "input_schema": _schema({}, []),
    },
    {
        "name": "evaluar_urgencia",
        "description": "Semaforo verde/amarillo/rojo: dice si el usuario puede seguir manejando y en que orden "
                       "reparar las fallas. Usala en todo diagnostico.",
        "input_schema": _schema({}, []),
    },
    {
        "name": "buscar_talleres",
        "description": "Busca mecanicos en la API de talleres por especialidad y recomienda el mejor "
                       "(calificacion, precio, distancia), con costo estimado de mano de obra y horarios libres. "
                       "Usala cuando la reparacion es dificultad 'taller', urgencia 'rojo' o el usuario pide mecanico.",
        "input_schema": _schema({
            "especialidad": {"type": "string",
                             "enum": ["motor", "electrico", "escape", "transmision", "enfriamiento", "general",
                                      "frenos", "suspension"]},
            "codigo": {"type": "string", "description": "Codigo OBD a reparar (ej. P0420), o vacio"},
        }, ["especialidad", "codigo"]),
    },
    {
        "name": "agendar_cita",
        "description": "Agenda una cita con un taller por la API. El usuario confirma en la terminal. "
                       "Usa un taller_id y un horario de buscar_talleres.",
        "input_schema": _schema({
            "taller_id": {"type": "string", "description": "Ej. T01"},
            "fecha_hora": {"type": "string", "description": "Exactamente como viene en los horarios, ej. 2026-11-25 09:00"},
            "motivo": {"type": "string", "description": "Codigos y problema, ej. P0420 catalizador"},
        }, ["taller_id", "fecha_hora", "motivo"]),
    },
    {
        "name": "cancelar_compra",
        "description": "Cancela un pedido de RefaccionesMX por su folio (los folios salen en ver_historial). "
                       "El usuario confirma antes. Solo si el usuario pide cancelar una compra o pedido.",
        "input_schema": _schema({"folio": {"type": "integer", "description": "Folio del pedido, ej. 1001"}},
                                ["folio"]),
    },
    {
        "name": "cancelar_cita",
        "description": "Cancela una cita con un taller por su folio (los folios salen en ver_historial). "
                       "El usuario confirma antes. Solo si el usuario pide cancelar una cita.",
        "input_schema": _schema({"folio": {"type": "integer", "description": "Folio de la cita, ej. 5001"}},
                                ["folio"]),
    },
    {
        "name": "consultar_guia",
        "description": "Guia del mecanico para DUDAS del cliente sin escanear: sintomas (ruidos, vibraciones, "
                       "humo, olores, fugas, no arranca, se calienta, se jala), testigos o luces del tablero. "
                       "Da posibles causas, urgencia y que hacer.",
        "input_schema": _schema({"pregunta": {"type": "string",
                                              "description": "La duda del cliente con sus palabras"}}, ["pregunta"]),
    },
    {
        "name": "revisar_mantenimiento",
        "description": "Servicios de mantenimiento que le tocan al carro segun su kilometraje e historial "
                       "(frenos, filtro de aire, llantas, bujias, banda de distribucion...).",
        "input_schema": _schema({}, []),
    },
]

NOMBRES_HERRAMIENTAS = {d["name"] for d in DEFINICIONES}
