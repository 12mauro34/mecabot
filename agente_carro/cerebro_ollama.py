"""
CEREBRO con Ollama: un LLM que corre en tu computadora (gratis, sin internet).

Ollama funciona como un servidor/API local en http://localhost:11434.
La libreria `ollama` le manda peticiones HTTP a esa direccion.

Modelo (descargalo una vez desde la terminal):
    ollama pull qwen2.5:7b
"""

import ast
import json
import re

MODELO = "qwen2.5:7b"  # cambialo por "qwen3:8b" si lo descargas: usa mejor las herramientas
MAX_PASOS = 20         # tope de herramientas por pregunta (los modelos chicos a veces se ciclan)
OPCIONES = {
    "temperature": 0.2,  # menos "creativo" = usa mejor las herramientas
    "num_ctx": 16384,    # memoria de la conversacion (el default de Ollama es chico)
}

# VERIFICADOR: los modelos chicos a veces contestan "de memoria" sin usar la herramienta.
# Si el usuario pide algo y no se uso la herramienta, el agente obliga al modelo a usarla.
# Frases de cosas que el usuario YA HIZO (para guardarlas en memoria). Aceptan errores comunes: hize, hise...
VEHICULO_DICHO = (r"\b(tengo|traigo|manejo|compr[eé])\b.{0,15}\b(un|una)\b.*\b(19|20)\d\d\b"
                  r"|registr\w*.{0,40}(carro|auto|coche|veh[ií]culo|camioneta)"
                  r"|(mi|el) (carro|auto|coche|veh[ií]culo) es (un|una)\b"
                  r"|cambi\w* (de|mi|el) (carro|auto|coche|veh[ií]culo)")
ACEITE_HECHO = (r"(cambi[eé]|cambiaron|hi[csz]e|hizo|hicieron|puse|pusieron|le (di|dieron)).{0,40}aceite"
                r"|aceite.{0,30}(cambi[eé]|cambiaron|puse|pusieron|hi[csz]e)")
MANTENIMIENTO_HECHO = (r"(\bd[ií]\b|dieron|hi[csz]e|hicieron|llev[eé]|hizo).{0,30}"
                       r"(mantenimiento|servicio|afinaci[oó]n|afine)")
REPARACION_HECHA = (r"(ya |hoy )?(cambi[eé]|repar[eé]|arregl[eé]|instal[eé]|me (cambiaron|repararon|arreglaron))\b"
                    r"(?!.{0,30}aceite)|" + MANTENIMIENTO_HECHO)

# Cuando el usuario pide un diagnostico con el escaner (si solo pregunta una duda, se usa la guia)
ESCANEO = (r"escane|diagn|qu[eé] (tiene|le pasa)|c[oó]digos? de falla|check engine|falla|revisa(r)? (mi|el) carro"
           r"|chec(a|ar|o) (mi|el) carro|un chequeo|un checo")

# Pedir que se CANCELE algo (nunca debe confundirse con comprar o agendar)
CANCELAR = r"cancel|anul|ya no (la|lo|las|los) quiero|ya no quiero (la|el|mi)|desagend|quita(r)? (la|el|mi) (cita|pedido|compra)"
CANCELAR_CITA = r"(" + CANCELAR + r").{0,40}\bcita|\bcita.{0,40}(" + CANCELAR + r")"
CANCELAR_COMPRA = r"(" + CANCELAR + r").{0,40}(compra|pedido|orden)|(compra|pedido|orden).{0,40}(" + CANCELAR + r")"
# Herramientas que NO se exigen ni se permiten cuando lo que se pide es cancelar
NO_AL_CANCELAR = {"comprar_pieza", "agendar_cita", "buscar_talleres", "buscar_precios"}

VERIFICACIONES = [
    # (patron en lo que pide el usuario, herramienta que debio usar)
    (CANCELAR_CITA, "cancelar_cita"),
    (CANCELAR_COMPRA, "cancelar_compra"),
    (VEHICULO_DICHO, "registrar_vehiculo"),
    (ACEITE_HECHO, "registrar_cambio_aceite"),
    (REPARACION_HECHA, "registrar_reparacion"),
    (r"\b[PCBUpcbu][0-9][0-9A-Fa-f]{3}\b", "diagnosticar_codigo"),  # pregunta por un codigo concreto
    (ESCANEO, "leer_escaner"),
    (r"precio|\bcuest[ae]n?\b|cu\w*nto (sale|salen)|d[oó]nde (compro|comprar)", "buscar_precios"),
    (r"aceite", "revisar_aceite"),
    (r"historial|qu[eé] le (he|hemos) (hecho|arreglado)|reparaciones", "ver_historial"),
    (r"\bc[oó]mpra(la|lo|las|los|me|r)?\b|p[ií]de(la|lo|las|los)|\bpedido\b", "comprar_pieza"),
    (r"mec[aá]nico|taller", "buscar_talleres"),
    (r"ruido|rechin|chill|suena|truena|humo|olor|huele|vibra|tiembla|testigo|foquito|\bfoco\b|luz (del|en el) tablero"
     r"|se calienta|sobrecalent|no (arranca|prende|enciende)|tironea|jalonea|se jala|se va (de lado|hacia)|gotea"
     r"|\bfuga\b|mancha|pierde (fuerza|potencia)|gasta mucha|se apaga|patina|golpe|aire acondicionado|parpadea"
     r"|direcci[oó]n.{0,15}(dura|pesada)|volante.{0,10}duro|clutch|embrague|cascabel|mofle|se descarga|\bmagna\b|premium"
     r"|qu[eé] gasolina|libras de aire|presi[oó]n de (las )?llantas|pedal del freno",
     "consultar_guia"),
    (r"\bcita\b|ag[eé]nda", "agendar_cita"),
    (r"seguir manejando|puedo manejar|urgente|peligro", "evaluar_urgencia"),
    (r"qu[eé] (mantenimiento|servicio)|le toca|me toca|necesita (mantenimiento|servicio)|mantenimiento.*\?",
     "revisar_mantenimiento"),
    (r"qu[eé] mantenimiento|le toca|me toca", "revisar_aceite"),
]

# Si ya se uso la primera, ya no se exige la segunda (ej. si ya agendo, no hace falta volver a buscar talleres)
YA_CUBIERTO_POR = {"buscar_talleres": "agendar_cita", "buscar_precios": "comprar_pieza",
                   "leer_escaner": "diagnosticar_codigo"}

# Pista extra para el modelo cuando el verificador lo corrige
PISTAS = {
    "comprar_pieza": "La herramienta comprar_pieza YA le pide confirmacion al usuario; llamala directamente.",
    "agendar_cita": "La herramienta agendar_cita YA le pide confirmacion al usuario; usa un taller_id y un "
                    "horario que vengan de buscar_talleres.",
    "registrar_reparacion": "Guarda la reparacion o el mantenimiento con los km y el costo que dijo el usuario "
                            "(si no dijo km, usa los km del carro guardado; si no dijo costo, usa 0).",
    "registrar_cambio_aceite": "Guarda el cambio de aceite. Si no dijo km, usa los km del carro guardado; "
                               "si no dijo el tipo, usa el aceite recomendado para su carro.",
    "cancelar_cita": "Usa el folio de la cita (sale en ver_historial). La herramienta YA pide confirmacion.",
    "cancelar_compra": "Usa el folio del pedido (sale en ver_historial). La herramienta YA pide confirmacion.",
    "consultar_guia": "Pasale a consultar_guia la duda del usuario con sus palabras.",
    "registrar_vehiculo": "El usuario dijo que carro tiene: guardalo PRIMERO (marca, modelo, anio, km) y "
                          "despues repite lo que haga falta (por ejemplo buscar_precios) con el carro correcto.",
}


# El modelo a veces ANUNCIA lo que va a hacer ("Buscando precios...") pero no llama la herramienta
ANUNCIO = re.compile(r"^\W*(perfecto,? )?(buscando|revisando|consultando|voy a|vamos a|procederemos|"
                     r"un momento|d[eé]jame)|\.\.\.\s*$", re.I)


MARCAS = {"nissan": "Nissan", "chevrolet": "Chevrolet", "chevy": "Chevrolet", "volkswagen": "Volkswagen",
          "vw": "Volkswagen", "toyota": "Toyota", "honda": "Honda", "ford": "Ford", "mazda": "Mazda", "kia": "Kia",
          "hyundai": "Hyundai", "seat": "SEAT", "renault": "Renault", "mitsubishi": "Mitsubishi", "suzuki": "Suzuki",
          "peugeot": "Peugeot", "jeep": "Jeep", "dodge": "Dodge", "chrysler": "Chrysler", "ram": "RAM", "bmw": "BMW",
          "mercedes": "Mercedes-Benz", "audi": "Audi", "fiat": "Fiat", "subaru": "Subaru", "mg": "MG", "byd": "BYD"}


def _km(texto: str) -> int | None:
    """'85,200 km', '85200 kilometros', 'a los 85 mil' -> 85200"""
    m = re.search(r"(\d{1,3}(?:[,. ]\d{3})+|\d+)\s*(mil\b)?\s*(km|kms|kil[oó]metros)\b", texto, re.I) \
        or re.search(r"\b(\d{1,3}(?:[,.]\d{3})+)\b", texto) or re.search(r"a los (\d+)\s*(mil)\b", texto, re.I)
    if not m:
        return None
    numero = int(re.sub(r"[,. ]", "", m.group(1)))
    return numero * 1000 if (m.lastindex or 0) >= 2 and m.group(2) and m.group(2).lower() == "mil" else numero


def _costo(texto: str) -> float:
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)|([\d,]+(?:\.\d+)?)\s*(pesos|mxn)|cost[oóa]\w*\s+(?:de\s+)?\$?([\d,]+)",
                  texto, re.I)
    if not m:
        return 0
    return float(next(g for g in (m.group(1), m.group(2), m.group(4)) if g).replace(",", ""))


def _vehiculo(texto: str) -> dict | None:
    """'tengo un Toyota Corolla 2015 con 168,900 km' -> marca, modelo, anio, km"""
    m = re.search(r"\b(" + "|".join(MARCAS) + r")\s+([a-z0-9-]+)", texto, re.I)
    anio = re.search(r"\b(19[89]\d|20[0-4]\d)\b(?!\s*(km|kms|kil))", texto, re.I)
    km = _km(texto)
    if not (m and anio and km):
        return None
    return {"marca": MARCAS[m.group(1).lower()], "modelo": m.group(2).capitalize(),
            "anio": int(anio.group(1)), "km": km}


def _argumentos_forzados(nombre: str, texto_usuario: str, schema: dict, carro: dict | None = None,
                         anteriores: str = "", memoria=None) -> dict | None:
    """Si el modelo se niega a usar una herramienta, el agente la ejecuta solo, cuando sabe los argumentos."""
    if not schema.get("required"):
        return {}
    if nombre in ("cancelar_cita", "cancelar_compra") and memoria is not None:
        # el folio que dijo el usuario, o el unico activo que haya
        activos = memoria.citas() if nombre == "cancelar_cita" else memoria.compras()
        folios = [a["folio"] for a in activos if a["estado"] == "activa" and a["folio"]]
        dicho = re.search(r"\b(\d{4})\b", texto_usuario)
        if dicho and int(dicho.group(1)) in folios:
            return {"folio": int(dicho.group(1))}
        return {"folio": folios[-1]} if len(folios) == 1 else None
    if nombre == "diagnosticar_codigo":
        codigo = re.search(r"\b[PCBU][0-9][0-9A-F]{3}\b", texto_usuario.upper())
        return {"codigo": codigo.group(0)} if codigo else None
    if nombre == "consultar_guia":
        return {"pregunta": texto_usuario.splitlines()[0]}
    if nombre == "registrar_vehiculo":  # los datos pueden venir en un mensaje anterior ("si, registralo")
        return _vehiculo(texto_usuario) or _vehiculo(anteriores)
    if nombre == "registrar_cambio_aceite":
        km = _km(texto_usuario) or (carro or {}).get("km")
        if not km:
            return None
        tipo = re.search(r"\b\d{1,2}w-?\d{2}\b[^,.]*", texto_usuario, re.I)
        if tipo:
            tipo = tipo.group(0).strip()
        elif carro:
            from datos import ACEITE_GENERICO, ACEITES
            tipo = ACEITES.get((carro["marca"].lower(), carro["modelo"].lower()), ACEITE_GENERICO)["tipo"]
        return {"km": km, "tipo_aceite": tipo or "no especificado"}
    if nombre == "registrar_reparacion":
        km = _km(texto_usuario) or (carro or {}).get("km")
        if not km:
            return None
        if re.search(MANTENIMIENTO_HECHO, texto_usuario, re.I):
            descripcion = "Mantenimiento / servicio: " + texto_usuario.splitlines()[0][:120]
        else:
            descripcion = texto_usuario.splitlines()[0][:120]
        return {"descripcion": descripcion, "km": km, "codigo": "", "costo": _costo(texto_usuario)}
    if nombre == "buscar_precios":
        from herramientas import pieza_mencionada
        pieza = pieza_mencionada(texto_usuario)
        return {"pieza": pieza} if pieza else None
    if nombre == "comprar_pieza":  # sin tienda = la mas barata; la herramienta igual pide confirmacion
        from herramientas import pieza_mencionada
        pieza = pieza_mencionada(texto_usuario)
        return {"pieza": pieza, "tienda": ""} if pieza else None
    return None


def _herramienta_faltante(texto_usuario: str, usadas: set[str], avisos: set[str]) -> str | None:
    cancelando = re.search(CANCELAR, texto_usuario, re.I)
    for patron, herramienta in VERIFICACIONES:
        if herramienta in usadas or herramienta in avisos or YA_CUBIERTO_POR.get(herramienta) in usadas:
            continue
        if cancelando and herramienta in NO_AL_CANCELAR:
            continue
        if re.search(patron, texto_usuario, re.I):
            return herramienta
    return None


# PERMISOS: las herramientas que GUARDAN cosas en memoria solo se usan si el usuario lo dijo.
# Asi el modelo no inventa reparaciones ni cambios de aceite.
PERMISOS = {
    "registrar_cambio_aceite": ACEITE_HECHO,
    "registrar_reparacion": r"\b(ya )?(cambi[eé]|repar[eé]|arregl[eé]|puse|instal[eé]|me (cambiaron|repararon|arreglaron))"
                            r"|" + MANTENIMIENTO_HECHO,
    "borrar_codigos": r"borra|apaga|quita",
    "leer_escaner": ESCANEO,  # para dudas no se escanea, a menos que el usuario lo pida
    "comprar_pieza": r"\bc[oó]mpra|p[ií]de|ordena|\bpedido\b",
    "cancelar_compra": CANCELAR,
    "cancelar_cita": CANCELAR,
}


def _permitida(nombre: str, textos_usuario: list[str]) -> bool:
    if nombre in ("comprar_pieza", "agendar_cita") and any(re.search(CANCELAR, t, re.I) for t in textos_usuario):
        return False  # "cancela la compra" NUNCA debe comprar (ni "cancela la cita" agendar)
    patron = PERMISOS.get(nombre)
    return patron is None or any(re.search(patron, t, re.I) for t in textos_usuario)


def _herramientas_ollama(definiciones: list[dict]) -> list[dict]:
    """Convierte nuestras definiciones al formato que entiende Ollama."""
    return [{"type": "function",
             "function": {"name": d["name"], "description": d["description"],
                          "parameters": d["input_schema"]}}
            for d in definiciones]


def _corregir_tipos(argumentos: dict, schema: dict) -> dict:
    """Los modelos chicos a veces mandan "85,000" (texto) en vez de 85000 (numero)."""
    limpios = {}
    for nombre, valor in (argumentos or {}).items():
        if nombre not in schema["properties"]:
            continue  # ignora argumentos inventados
        tipo = schema["properties"][nombre].get("type")
        try:
            if tipo == "number" and not isinstance(valor, (int, float)):
                valor = float(str(valor).replace("$", "").replace(",", "").replace("km", ""))
            elif tipo == "integer" and not isinstance(valor, int):
                valor = int(float(str(valor).replace(",", "").replace("km", "")))
            elif tipo == "string" and not isinstance(valor, str):
                valor = "" if valor is None else str(valor)
            elif tipo == "array" and not isinstance(valor, list):
                valor = list(ast.literal_eval(str(valor))) if str(valor).startswith("[") else [valor]
        except (ValueError, SyntaxError):
            pass  # que la herramienta marque el error y el modelo lo corrija
        limpios[nombre] = valor
    for nombre in schema.get("required", []):  # campos de texto opcionales que el modelo omitio
        if nombre not in limpios:
            tipo = schema["properties"][nombre].get("type")
            if tipo == "string":
                limpios[nombre] = ""
            elif tipo == "number":
                limpios[nombre] = 0
    return limpios


def _herramienta_por_argumentos(argumentos: dict, schemas: dict[str, dict]) -> str | None:
    """Adivina que herramienta quiso usar el modelo viendo solo los argumentos.
    Ej. {"pieza": "bujias", "tienda": "eBay"} -> comprar_pieza."""
    claves = set(argumentos)
    candidatas = []
    for nombre, schema in schemas.items():
        propiedades = set(schema["properties"])
        faltan = propiedades - claves
        # todas las claves deben existir en la herramienta; solo pueden faltar campos de texto
        if claves and claves <= propiedades and all(schema["properties"][f].get("type") == "string" for f in faltan):
            candidatas.append((len(faltan), nombre))
    candidatas.sort()
    if not candidatas or (len(candidatas) > 1 and candidatas[0][0] == candidatas[1][0]):
        return None  # ninguna o empate: mejor no adivinar
    return candidatas[0][1]


def _llamadas_en_texto(contenido: str, schemas: dict[str, dict]) -> list[tuple[str, dict]]:
    """A veces el modelo ESCRIBE la llamada como texto (a veces en un bloque ```json) en vez de ejecutarla:
        {"name": "buscar_precios", "arguments": {"pieza": "bujias"}}   o solo   {"pieza": "bujias"}
    Aqui la detectamos para ejecutarla de todos modos."""
    llamadas = []
    decodificador = json.JSONDecoder()
    texto = contenido or ""
    i = texto.find("{")
    while i != -1:
        try:
            datos, fin = decodificador.raw_decode(texto, i)
        except json.JSONDecodeError:
            i = texto.find("{", i + 1)
            continue
        if isinstance(datos, dict):
            if datos.get("name") in schemas:
                llamadas.append((datos["name"], datos.get("arguments") or {}))
            else:
                nombre = _herramienta_por_argumentos(datos, schemas)
                if nombre:
                    llamadas.append((nombre, datos))
        i = texto.find("{", fin)
    return llamadas


# Si el usuario solo dice "si", lo que acepta es la ultima pregunta del agente
AFIRMACION = re.compile(r"^\W*(s[ií]?|ok|va|dale|claro|sale|adelante|hazlo|yes|por ?favor|de acuerdo)\b", re.I)


def _texto_a_verificar(texto: str, ultima_respuesta: str) -> str:
    preguntas = re.findall(r"¿[^¿?]*\?", ultima_respuesta or "")
    if AFIRMACION.search(texto) and len(texto) < 40 and preguntas:
        return f"{texto}\n{preguntas[-1]}"  # solo la ultima pregunta, no todo lo que dijo antes
    return texto


def revisar_ollama() -> None:
    """Revisa que Ollama este abierto y que el modelo este descargado."""
    import ollama
    try:
        disponibles = {m.model for m in ollama.list().models}
    except ConnectionError:
        raise SystemExit("No encuentro Ollama. Abrelo (icono de la llama junto al reloj) y vuelve a intentar.")
    if not any(m.startswith(MODELO) for m in disponibles):
        raise SystemExit(f"Falta el modelo. Corre en la terminal:  ollama pull {MODELO}")


def _avisar_en_terminal(tipo: str, texto: str) -> None:
    print(f"  [{tipo}] {texto}")


class AgenteOllama:
    """El ciclo del agente (pensar -> usar herramienta -> observar) para un turno.
    Lo usan la terminal (modo_ollama) y la interfaz web (web.py)."""

    def __init__(self, herramientas, definiciones: list[dict], instrucciones: str, avisar=None):
        import tiendas

        self.herramientas = herramientas
        self.instrucciones = instrucciones
        self.tools = _herramientas_ollama(definiciones)
        self.schemas = {d["name"]: d["input_schema"] for d in definiciones}
        self.avisar_fuera = avisar or _avisar_en_terminal
        self.pasos: list[dict] = []
        tiendas.avisar = lambda mensaje: self._avisar("API", mensaje)  # los [API] tambien son pasos
        self.nueva_conversacion()

    # ---- conversaciones (se guardan en la memoria) -------------------------
    def nueva_conversacion(self) -> None:
        self.mensajes = [{"role": "system", "content": self.instrucciones}]
        self.ultima_respuesta = ""
        self.conversacion_id = None

    def cargar_conversacion(self, conversacion_id: int) -> list[dict]:
        """Retoma una conversacion guardada: el modelo vuelve a ver lo que se hablo."""
        memoria = self.herramientas.memoria
        guardados = memoria.mensajes(conversacion_id)
        carro = memoria.carro_de_conversacion(conversacion_id)
        if carro:  # al abrir una conversacion vieja, vuelve su carro
            memoria.activar_vehiculo(carro)
        self.nueva_conversacion()
        self.conversacion_id = conversacion_id
        for m in guardados:
            self.mensajes.append({"role": "user" if m["rol"] == "usuario" else "assistant",
                                  "content": m["texto"]})
        bot = [m for m in guardados if m["rol"] == "mecabot"]
        self.ultima_respuesta = bot[-1]["texto"] if bot else ""
        return guardados

    def _guardar_ofertas(self, herramienta: str, resultado: str) -> None:
        """Guarda los precios REALES que dieron las APIs (con los links de eBay), para que la
        interfaz los muestre como tarjetas aunque el modelo no los escriba en su respuesta."""
        try:
            datos = json.loads(resultado)
        except (TypeError, ValueError):
            return
        grupos = []
        if herramienta == "buscar_precios":
            locales = datos.get("refaccionesmx")
            grupos.append({"pieza": datos.get("pieza", ""),
                           "locales": locales.get("ofertas", []) if isinstance(locales, dict) else [],
                           "ebay": (datos.get("ebay") or {}).get("resultados", []),
                           "nota_ebay": (datos.get("ebay") or {}).get("nota", "")})
        else:  # revisar_aceite: ofertas de aceite y filtro de la tienda local
            for pieza, clave in (("aceite de motor", "donde_comprar_aceite"), ("filtro de aceite", "donde_comprar_filtro")):
                if isinstance(datos.get(clave), list):
                    grupos.append({"pieza": pieza, "locales": datos[clave], "ebay": [], "nota_ebay": ""})
        for g in grupos:
            if g["locales"] or g["ebay"]:
                self.pasos = [p for p in self.pasos if not (p["tipo"] == "ofertas" and p["texto"] == g["pieza"])]
                self.pasos.append({"tipo": "ofertas", "texto": g["pieza"], "datos": g})

    def _avisar(self, tipo: str, texto: str) -> None:
        self.pasos.append({"tipo": tipo, "texto": texto})
        self.avisar_fuera(tipo, texto)

    # ---- un turno -----------------------------------------------------------
    def responder(self, texto: str) -> str:
        import ollama

        herramientas, mensajes, schemas = self.herramientas, self.mensajes, self.schemas
        memoria = herramientas.memoria
        if self.conversacion_id is None:
            self.conversacion_id = memoria.nueva_conversacion(texto)
        memoria.guardar_mensaje(self.conversacion_id, "usuario", texto)
        self.pasos = []

        # Contexto para que el modelo no invente datos del carro
        carro = memoria.vehiculo()
        contexto = (f"(Carro guardado en memoria: {carro['marca']} {carro['modelo']} {carro['anio']}, "
                    f"{carro['km']} km)" if carro else "(No hay carro guardado en memoria todavia)")
        mensajes.append({"role": "user", "content": f"{texto}\n\n{contexto}"})
        verificar = _texto_a_verificar(texto, self.ultima_respuesta)  # "si" -> acepta la ultima pregunta

        usadas: set[str] = set()
        avisos: set[str] = set()
        herramientas.nuevo_turno()
        rondas_chequeo = 0
        anuncio_avisado = False
        bloqueos = 0  # veces que el modelo intento algo bloqueado en este turno
        final = "Me hice bolas con esa pregunta. Intenta decirla mas sencilla."

        # Ciclo del agente: pensar -> usar herramienta -> observar -> repetir
        for _ in range(MAX_PASOS):
            respuesta = ollama.chat(model=MODELO, messages=mensajes, tools=self.tools, options=OPCIONES)
            mensaje = respuesta.message

            if mensaje.tool_calls:
                llamadas = [(c.function.name, c.function.arguments) for c in mensaje.tool_calls]
            else:
                llamadas = _llamadas_en_texto(mensaje.content, schemas)
            mensajes.append(mensaje)

            if not llamadas:
                # Dijo "Buscando..." pero no llamo nada: se borra ese mensaje y se le pide que la llame
                if ANUNCIO.search(mensaje.content or "") and not anuncio_avisado:
                    anuncio_avisado = True
                    mensajes.pop()
                    self._avisar("verificador", "el modelo dijo que lo haria pero no uso la herramienta")
                    mensajes.append({"role": "user", "content":
                                     "(Aviso del sistema: no escribas que lo vas a hacer; llama la herramienta "
                                     "ahora y despues contesta con los resultados.)"})
                    continue

                # Ya se le aviso y aun asi no la uso: el agente la ejecuta directamente
                ignoradas = [h for h in avisos if h not in usadas]
                anteriores = " ".join(m["content"] for m in mensajes[-12:-1]
                                      if isinstance(m, dict) and m.get("role") == "user")
                forzadas = [(h, _argumentos_forzados(h, verificar, schemas[h], memoria.vehiculo(), anteriores,
                                                     memoria))
                            for h in ignoradas]
                forzadas = [(h, a) for h, a in forzadas if a is not None]
                if forzadas:
                    mensajes.pop()  # se descarta la respuesta sin datos
                    for h, _ in forzadas:
                        self._avisar("verificador", f"el modelo ignoro el aviso; el agente ejecuta {h} directamente")
                    mensajes.append({"role": "assistant", "content": "", "tool_calls":
                                     [{"function": {"name": h, "arguments": a}} for h, a in forzadas]})
                    llamadas = forzadas

            if not llamadas:
                faltante = _herramienta_faltante(verificar, usadas, avisos)
                if faltante:  # solo se le avisa una vez por herramienta
                    avisos.add(faltante)
                    self._avisar("verificador", f"el modelo no uso {faltante}; se le pide que la use")
                    mensajes.append({"role": "user", "content":
                                     f"(Aviso del sistema: no usaste la herramienta {faltante}. "
                                     f"Usala ahora; no contestes de memoria. {PISTAS.get(faltante, '')})"})
                    continue

                # DOBLE CHEQUEO: antes de contestar un diagnostico, revisa que no falte nada
                # (solo si el usuario pidio un diagnostico; en una duda no se fuerza todo el diagnostico)
                pendientes = herramientas.pendientes() if re.search(ESCANEO, verificar, re.I) else []
                textos = [t for t, _, _ in pendientes]
                if pendientes and 1 <= rondas_chequeo < 3:
                    # el modelo ya tuvo su oportunidad: el agente completa lo que falta el mismo
                    rondas_chequeo += 1
                    mensajes.pop()  # se descarta la respuesta incompleta (podria traer datos inventados)
                    self._avisar("doble chequeo", f"el agente completa lo que falto: {'; '.join(textos)}")
                    llamadas = [(h, a) for _, h, a in pendientes]
                    mensajes.append({"role": "assistant", "content": "", "tool_calls":
                                     [{"function": {"name": h, "arguments": a}} for h, a in llamadas]})
                elif pendientes and rondas_chequeo == 0:
                    rondas_chequeo += 1
                    self._avisar("doble chequeo", f"falta: {'; '.join(textos)}")
                    mensajes.append({"role": "user", "content":
                                     "(Doble chequeo del sistema: antes de contestar te falto usar: "
                                     + "; ".join(textos) + ". Hazlo ahora y luego da la respuesta "
                                     "completa: que tiene, si puede manejar, que puede arreglar el mismo, "
                                     "que necesita mecanico (con el taller recomendado) y precios.)"})
                    continue
                if not llamadas:
                    if rondas_chequeo:
                        self._avisar("doble chequeo", "completo" if not pendientes
                                     else f"quedo pendiente: {'; '.join(textos)}")
                    final = mensaje.content or ""
                    break

            cola = list(llamadas)
            while cola:
                nombre, argumentos = cola.pop(0)
                usadas.add(nombre)
                args = _corregir_tipos(argumentos, schemas.get(nombre, {"properties": {}}))
                if not _permitida(nombre, [verificar]):
                    bloqueos += 1
                    faltante = _herramienta_faltante(verificar, usadas, set())
                    self._avisar("bloqueado", f"{nombre}: el usuario no pidio eso")
                    mensajes.append({"role": "tool", "tool_name": nombre, "content":
                                     "Bloqueado: el usuario no dijo que hiciera eso. No lo inventes."
                                     + (f" Para esta pregunta usa {faltante}." if faltante else "")})
                    # Si el modelo insiste en algo bloqueado, el agente usa la herramienta correcta
                    if bloqueos >= 2 and faltante and faltante not in usadas:
                        anteriores = " ".join(m["content"] for m in mensajes[-12:]
                                              if isinstance(m, dict) and m.get("role") == "user")
                        forzados = _argumentos_forzados(faltante, verificar, schemas[faltante],
                                                        memoria.vehiculo(), anteriores, memoria)
                        if forzados is not None:
                            self._avisar("verificador", f"el modelo insiste en {nombre}; el agente ejecuta "
                                                        f"{faltante} directamente")
                            mensajes.append({"role": "assistant", "content": "", "tool_calls":
                                             [{"function": {"name": faltante, "arguments": forzados}}]})
                            cola.append((faltante, forzados))
                    continue
                self._avisar("herramienta", f"{nombre} {json.dumps(args, ensure_ascii=False)}")
                try:
                    resultado = herramientas.ejecutar(nombre, args)
                except Exception as e:
                    resultado = f"Error: {e}. Revisa los argumentos e intenta de nuevo."
                mensajes.append({"role": "tool", "content": resultado, "tool_name": nombre})
                if nombre in ("buscar_precios", "revisar_aceite"):
                    self._guardar_ofertas(nombre, resultado)

        self.ultima_respuesta = final
        memoria.guardar_mensaje(self.conversacion_id, "mecabot", final, self.pasos)
        memoria.ligar_conversacion(self.conversacion_id)  # por si registro un carro en este turno
        return final


def modo_ollama(herramientas, definiciones: list[dict], instrucciones: str) -> None:
    """Modo terminal: escribes en CMD y el agente contesta."""
    revisar_ollama()
    agente = AgenteOllama(herramientas, definiciones, instrucciones)

    print(f"Cerebro: Ollama ({MODELO}) en tu computadora.")
    print("Escribe tu pregunta (o 'salir'). Ejemplos:")
    print("  - tengo un Nissan Versa 2018 con 85,000 km, escanea mi carro y dime que tiene")
    print("  - cuanto cuestan las bujias y donde estan mas baratas?")
    print("  - me toca cambio de aceite?\n")

    while True:
        try:
            texto = input("Tu: ").strip().lstrip("﻿")
        except (EOFError, KeyboardInterrupt):
            break
        if texto.lower() in ("salir", "exit", "q"):
            break
        if texto:
            print(f"\nMecaBot: {agente.responder(texto)}\n")
