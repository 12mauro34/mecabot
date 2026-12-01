"""
Datos simulados que usa el agente.

En un proyecto real esto vendria de:
  - CODIGOS_OBD  -> una base de datos de codigos OBD-II (o el propio LLM)
  - CATALOGO     -> la API de una tienda (eBay, Mercado Libre, AutoZone...)
  - ACEITES      -> el manual del fabricante
"""

# ---------------------------------------------------------------------------
# Codigos de falla OBD-II (DTC). Los que empiezan con P son de motor/transmision.
# ---------------------------------------------------------------------------
CODIGOS_OBD = {
    "P0300": {
        "descripcion": "Fallas de encendido aleatorias / multiples cilindros",
        "gravedad": "alta",
        "causas": ["Bujias desgastadas", "Bobinas de encendido", "Fuga de vacio", "Inyectores sucios"],
        "piezas": ["bujias", "bobina de encendido"],
    },
    "P0301": {
        "descripcion": "Falla de encendido en el cilindro 1",
        "gravedad": "alta",
        "causas": ["Bujia del cilindro 1 desgastada", "Bobina del cilindro 1 danada", "Inyector 1 tapado"],
        "piezas": ["bujias", "bobina de encendido"],
    },
    "P0171": {
        "descripcion": "Sistema demasiado pobre (banco 1): entra mucho aire o poca gasolina",
        "gravedad": "media",
        "causas": ["Fuga de vacio", "Sensor MAF sucio", "Filtro de gasolina tapado", "Bomba de gasolina debil"],
        "piezas": ["sensor MAF", "filtro de gasolina"],
    },
    "P0420": {
        "descripcion": "Eficiencia del catalizador por debajo del limite (banco 1)",
        "gravedad": "media",
        "causas": ["Convertidor catalitico desgastado", "Sensor de oxigeno trasero danado"],
        "piezas": ["sensor de oxigeno", "convertidor catalitico"],
    },
    "P0128": {
        "descripcion": "El motor tarda en llegar a temperatura (termostato)",
        "gravedad": "baja",
        "causas": ["Termostato abierto o pegado", "Sensor de temperatura defectuoso"],
        "piezas": ["termostato"],
    },
    "P0442": {
        "descripcion": "Fuga pequena en el sistema de vapores de gasolina (EVAP)",
        "gravedad": "baja",
        "causas": ["Tapon de gasolina mal cerrado o danado", "Manguera EVAP fisurada"],
        "piezas": ["tapon de gasolina"],
    },
    "P0562": {
        "descripcion": "Voltaje del sistema bajo",
        "gravedad": "media",
        "causas": ["Bateria debil", "Alternador fallando", "Terminales sulfatadas"],
        "piezas": ["bateria", "alternador"],
    },
    "P0700": {
        "descripcion": "Falla en el sistema de control de la transmision",
        "gravedad": "alta",
        "causas": ["Aceite de transmision bajo o quemado", "Solenoide de transmision", "Modulo TCM"],
        "piezas": ["aceite de transmision"],
    },
}

# ---------------------------------------------------------------------------
# Catalogo de piezas con precios simulados (MXN) en distintas tiendas.
# ---------------------------------------------------------------------------
CATALOGO = {
    "bujias": [
        {"tienda": "AutoZone", "marca": "NGK Iridium (juego de 4)", "precio": 780, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "NGK Iridium (juego de 4)", "precio": 690, "envio": "2 dias"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Champion Cobre (juego de 4)", "precio": 320, "envio": "Recoger hoy"},
    ],
    "bobina de encendido": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 1150, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "Generica", "precio": 640, "envio": "3 dias"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Bosch", "precio": 1290, "envio": "Manana"},
    ],
    "sensor MAF": [
        {"tienda": "AutoZone", "marca": "Duralast", "precio": 2100, "envio": "Manana"},
        {"tienda": "Mercado Libre", "marca": "Bosch", "precio": 1850, "envio": "2 dias"},
    ],
    "filtro de gasolina": [
        {"tienda": "AutoZone", "marca": "Fram", "precio": 260, "envio": "Recoger hoy"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Gonher", "precio": 190, "envio": "Recoger hoy"},
    ],
    "sensor de oxigeno": [
        {"tienda": "AutoZone", "marca": "Bosch", "precio": 1450, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "Denso", "precio": 1320, "envio": "2 dias"},
    ],
    "convertidor catalitico": [
        {"tienda": "Mercado Libre", "marca": "Universal", "precio": 4200, "envio": "4 dias"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Walker", "precio": 6900, "envio": "3 dias"},
    ],
    "termostato": [
        {"tienda": "AutoZone", "marca": "Stant", "precio": 380, "envio": "Recoger hoy"},
        {"tienda": "Refaccionaria El Gallo", "marca": "Gates", "precio": 350, "envio": "Recoger hoy"},
    ],
    "tapon de gasolina": [
        {"tienda": "AutoZone", "marca": "Stant", "precio": 210, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "Generico", "precio": 140, "envio": "2 dias"},
    ],
    "bateria": [
        {"tienda": "AutoZone", "marca": "Duralast 42-500", "precio": 2450, "envio": "Recoger hoy (instalacion gratis)"},
        {"tienda": "Refaccionaria El Gallo", "marca": "LTH L-42-500", "precio": 2300, "envio": "Recoger hoy"},
    ],
    "alternador": [
        {"tienda": "AutoZone", "marca": "Duralast reconstruido", "precio": 3200, "envio": "Manana"},
        {"tienda": "Mercado Libre", "marca": "Nuevo generico", "precio": 2700, "envio": "3 dias"},
    ],
    "aceite de transmision": [
        {"tienda": "AutoZone", "marca": "Valvoline CVT (4 L)", "precio": 1100, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "Nissan NS-3 CVT (4 L)", "precio": 1350, "envio": "2 dias"},
    ],
    "aceite de motor": [
        {"tienda": "AutoZone", "marca": "Mobil 1 sintetico (4 L)", "precio": 890, "envio": "Recoger hoy"},
        {"tienda": "Walmart", "marca": "Castrol GTX Magnatec sintetico (4 L)", "precio": 720, "envio": "Recoger hoy"},
        {"tienda": "Mercado Libre", "marca": "Quaker State sintetico (4 L)", "precio": 640, "envio": "2 dias"},
    ],
    "filtro de aceite": [
        {"tienda": "AutoZone", "marca": "Fram", "precio": 150, "envio": "Recoger hoy"},
        {"tienda": "Walmart", "marca": "Gonher", "precio": 95, "envio": "Recoger hoy"},
    ],
}

# ---------------------------------------------------------------------------
# Especificacion de aceite por modelo (simulada, basada en manuales comunes).
# ---------------------------------------------------------------------------
ACEITES = {
    ("nissan", "versa"): {"tipo": "5W-30 sintetico", "litros": 3.4, "cada_km": 10000},
    ("nissan", "sentra"): {"tipo": "0W-20 sintetico", "litros": 4.4, "cada_km": 10000},
    ("chevrolet", "aveo"): {"tipo": "5W-30 semisintetico", "litros": 3.75, "cada_km": 8000},
    ("volkswagen", "jetta"): {"tipo": "5W-40 sintetico (VW 502.00)", "litros": 4.0, "cada_km": 15000},
    ("toyota", "corolla"): {"tipo": "0W-20 sintetico", "litros": 4.4, "cada_km": 10000},
    ("honda", "civic"): {"tipo": "0W-20 sintetico", "litros": 3.7, "cada_km": 10000},
    ("mazda", "3"): {"tipo": "0W-20 sintetico", "litros": 4.2, "cada_km": 10000},
}
ACEITE_GENERICO = {"tipo": "5W-30 sintetico (revisa tu manual)", "litros": 4.0, "cada_km": 10000}

# ---------------------------------------------------------------------------
# Que tan dificil es cada reparacion y que tan urgente es (para DECIDIR).
#   dificultad: "facil" (lo haces tu) | "media" (tu, con herramienta basica) | "taller"
#   urgencia:   "verde" (puedes manejar) | "amarillo" (repara pronto) | "rojo" (no manejes)
# ---------------------------------------------------------------------------
REPARACION = {
    "P0300": {"dificultad": "media", "especialidad": "motor", "horas_mano_obra": 1.5, "urgencia": "rojo",
              "nota": "Cambiar bujias es sencillo; si sigue la falla, las bobinas/inyectores van al taller. "
                      "Manejar asi puede danar el catalizador."},
    "P0301": {"dificultad": "media", "especialidad": "motor", "horas_mano_obra": 1.0, "urgencia": "rojo",
              "nota": "Empieza por la bujia y la bobina del cilindro 1. Manejar asi puede danar el catalizador."},
    "P0171": {"dificultad": "taller", "especialidad": "motor", "horas_mano_obra": 1.5, "urgencia": "amarillo",
              "nota": "Encontrar una fuga de vacio necesita equipo de diagnostico (prueba de humo)."},
    "P0420": {"dificultad": "taller", "especialidad": "escape", "horas_mano_obra": 2.0, "urgencia": "amarillo",
              "nota": "Cambiar catalizador o sensor de oxigeno requiere elevador y llaves especiales."},
    "P0128": {"dificultad": "media", "especialidad": "enfriamiento", "horas_mano_obra": 1.5, "urgencia": "verde",
              "nota": "El termostato se cambia con herramienta basica, pero hay que purgar el anticongelante."},
    "P0442": {"dificultad": "facil", "especialidad": "general", "horas_mano_obra": 0.2, "urgencia": "verde",
              "nota": "Casi siempre es el tapon de gasolina: aprietalo o cambialo."},
    "P0562": {"dificultad": "media", "especialidad": "electrico", "horas_mano_obra": 1.0, "urgencia": "amarillo",
              "nota": "La bateria la cambias tu (o te la instalan gratis); si es el alternador, va al taller. "
                      "El carro podria no arrancar."},
    "P0700": {"dificultad": "taller", "especialidad": "transmision", "horas_mano_obra": 3.0, "urgencia": "rojo",
              "nota": "Las transmisiones necesitan especialista. Manejar asi puede romperla."},
}

# ---------------------------------------------------------------------------
# Talleres mecanicos (los sirve la API local en /api/talleres).
# ---------------------------------------------------------------------------
TALLERES = [
    {"id": "T01", "nombre": "Taller Electrico Volta", "especialidades": ["electrico"],
     "calificacion": 4.8, "precio_hora": 350, "distancia_km": 3.2, "telefono": "33 1234 5601"},
    {"id": "T02", "nombre": "Servicio Automotriz Hernandez", "especialidades": ["motor", "enfriamiento", "general"],
     "calificacion": 4.5, "precio_hora": 300, "distancia_km": 1.5, "telefono": "33 1234 5602"},
    {"id": "T03", "nombre": "Mofles y Catalizadores El Rapido", "especialidades": ["escape"],
     "calificacion": 4.2, "precio_hora": 250, "distancia_km": 4.8, "telefono": "33 1234 5603"},
    {"id": "T04", "nombre": "Transmisiones Automaticas GDL", "especialidades": ["transmision"],
     "calificacion": 4.7, "precio_hora": 450, "distancia_km": 6.1, "telefono": "33 1234 5604"},
    {"id": "T05", "nombre": "Clinica Automotriz Premium (agencia)",
     "especialidades": ["motor", "electrico", "enfriamiento", "transmision", "escape", "general", "frenos",
                        "suspension"],
     "calificacion": 4.6, "precio_hora": 650, "distancia_km": 8.0, "telefono": "33 1234 5605"},
    {"id": "T06", "nombre": "Taller Mecanico Don Pepe", "especialidades": ["motor", "enfriamiento", "general", "escape"],
     "calificacion": 4.0, "precio_hora": 200, "distancia_km": 2.4, "telefono": "33 1234 5606"},
    {"id": "T07", "nombre": "Frenos y Suspension Martinez", "especialidades": ["frenos", "suspension"],
     "calificacion": 4.6, "precio_hora": 280, "distancia_km": 2.9, "telefono": "33 1234 5607"},
]

# ---------------------------------------------------------------------------
# Mantenimiento preventivo por kilometraje (aproximado, revisa tu manual).
#   palabras: como reconocerlo en el historial de reparaciones
# ---------------------------------------------------------------------------
MANTENIMIENTO = [
    {"servicio": "Rotacion y revision de llantas", "cada_km": 10000, "palabras": ["llanta", "rotacion"]},
    {"servicio": "Filtro de aire", "cada_km": 20000, "palabras": ["filtro de aire"]},
    {"servicio": "Revision de frenos (balatas)", "cada_km": 20000, "palabras": ["freno", "balata"]},
    {"servicio": "Bujias", "cada_km": 40000, "palabras": ["bujia"]},
    {"servicio": "Liquido de frenos", "cada_km": 40000, "palabras": ["liquido de frenos"]},
    {"servicio": "Anticongelante", "cada_km": 60000, "palabras": ["anticongelante", "refrigerante"]},
    {"servicio": "Banda de distribucion", "cada_km": 100000, "palabras": ["banda de distribucion", "distribucion"]},
]

# ---------------------------------------------------------------------------
# Conocimiento extra (conocimiento.py): ~60 codigos mas, piezas nuevas y guia de sintomas
# ---------------------------------------------------------------------------
from conocimiento import CATALOGO_EXTRA, CODIGOS_EXTRA, REPARACION_EXTRA  # noqa: E402

CODIGOS_OBD.update(CODIGOS_EXTRA)
REPARACION.update(REPARACION_EXTRA)
CATALOGO.update(CATALOGO_EXTRA)

# ---------------------------------------------------------------------------
# Mas datos (mas_datos.py): codigos, aceites de carros comunes, mantenimiento, guia y talleres
# ---------------------------------------------------------------------------
import conocimiento  # noqa: E402
from mas_datos import (ACEITES_MAS, CATALOGO_MAS, CODIGOS_MAS, GUIA_MAS,  # noqa: E402
                       MANTENIMIENTO_MAS, TALLERES_MAS)

for _codigo, _v in CODIGOS_MAS.items():
    CODIGOS_OBD[_codigo] = {"descripcion": _v["d"], "gravedad": _v["g"], "causas": _v["c"], "piezas": _v["p"]}
    REPARACION[_codigo] = dict(zip(("dificultad", "especialidad", "horas_mano_obra", "urgencia", "nota"), _v["r"]))
CATALOGO.update(CATALOGO_MAS)
ACEITES.update(ACEITES_MAS)
MANTENIMIENTO.extend(MANTENIMIENTO_MAS)
TALLERES.extend(TALLERES_MAS)
conocimiento.GUIA.extend(GUIA_MAS)
