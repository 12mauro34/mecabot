"""
CLIENTES DE APIs de tiendas (las herramientas los usan para buscar y comprar piezas).

1. RefaccionesMX (tienda_api.py): API REST local. Busca piezas y hace pedidos.
2. eBay Browse API: precios reales de eBay (EE.UU.). Necesita claves gratis de
   https://developer.ebay.com  ->  variables EBAY_CLIENT_ID y EBAY_CLIENT_SECRET.
3. Frankfurter API: tipo de cambio USD -> MXN (gratis, sin claves).
"""

import base64
import os
import time

import requests

TIENDA_URL = f"http://127.0.0.1:{os.environ.get('TIENDA_PUERTO', '5050')}"
VERSION_VIEJA = ("La API local que esta corriendo es una version vieja (sin talleres). "
                 "Cierra el agente y tienda_api.py, y vuelve a abrir el agente.")
EBAY_TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
EBAY_BUSQUEDA_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"
EBAY_CATEGORIA_AUTOPARTES = "6030"  # Car & Truck Parts & Accessories
CAMBIO_URL = "https://api.frankfurter.app/latest?from=USD&to=MXN"
TIEMPO_MAX = 10  # segundos

# eBay esta en ingles: traducimos el nombre de la pieza para buscar
PIEZAS_EN_INGLES = {
    "bujias": "spark plugs", "bobina de encendido": "ignition coil", "sensor MAF": "mass air flow sensor",
    "filtro de gasolina": "fuel filter", "sensor de oxigeno": "oxygen sensor",
    "convertidor catalitico": "catalytic converter", "termostato": "thermostat", "tapon de gasolina": "gas cap",
    "bateria": "car battery", "alternador": "alternator", "aceite de transmision": "CVT transmission fluid",
    "aceite de motor": "synthetic motor oil 5W-30", "filtro de aceite": "oil filter",
}
from conocimiento import PIEZAS_EN_INGLES_EXTRA  # noqa: E402

from mas_datos import PIEZAS_EN_INGLES_MAS  # noqa: E402

PIEZAS_EN_INGLES.update(PIEZAS_EN_INGLES_EXTRA)
PIEZAS_EN_INGLES.update(PIEZAS_EN_INGLES_MAS)
# Piezas que NO estan en la tienda local, pero si se pueden buscar en eBay (palabra clave -> ingles)
OTRAS_PIEZAS_EN_INGLES = {
    "parabrisas": "windshield glass", "vidrio": "windshield glass", "cristal": "windshield glass",
    "llanta": "tire", "neumatico": "tire", "faro": "headlight assembly", "calavera": "tail light",
    "espejo": "side mirror", "balata": "brake pads", "freno": "brake pads", "disco": "brake rotor",
    "amortiguador": "shock absorber", "radiador": "radiator", "bomba de agua": "water pump",
    "banda": "serpentine belt", "limpiaparabrisas": "wiper blades", "pluma": "wiper blades",
    "marcha": "starter motor", "clutch": "clutch kit", "embrague": "clutch kit",
}
# eBay mezcla accesorios con la pieza (ej. buscas bateria y salen terminales): esos se quitan
ACCESORIOS = ("terminal", "clamp", "hold down", "tie down", "bracket", "disconnect", "switch",
              "charger", "tester", "cable", "cover", "tool", "socket", "wrench", "sticker", "decal",
              "sensor", "housing", "relay", "fuse")


def pieza_en_ingles(pieza: str) -> str:
    """Traduce la pieza para buscarla en eBay (eBay EE.UU. esta en ingles)."""
    if pieza in PIEZAS_EN_INGLES:
        return PIEZAS_EN_INGLES[pieza]
    texto = pieza.lower()
    for palabra, ingles in OTRAS_PIEZAS_EN_INGLES.items():
        if palabra in texto:
            return ingles
    return pieza


# Quien recibe los avisos de las APIs: la terminal (print) o la interfaz web
avisar = None


def _log(mensaje: str) -> None:
    """Avisa cada llamada a una API (para ver que hace el agente por dentro)."""
    if avisar:
        avisar(mensaje)
    else:
        print(f"  [API] {mensaje}")


def _detalle_error(e: requests.RequestException) -> str:
    """Saca el mensaje de error que manda la API (sin mostrar claves)."""
    respuesta = getattr(e, "response", None)
    if respuesta is None:
        return str(e)
    try:
        datos = respuesta.json()
        mensaje = (datos.get("error_description") or datos.get("error")
                   or (datos.get("errors") or [{}])[0].get("message"))
    except ValueError:
        mensaje = respuesta.text[:200]
    return f"HTTP {respuesta.status_code}: {mensaje}"


# ---------------------------------------------------------------------- #
# 1. Tienda local RefaccionesMX
# ---------------------------------------------------------------------- #
def tienda_en_linea() -> bool:
    try:
        return requests.get(f"{TIENDA_URL}/api/salud", timeout=2).ok
    except requests.RequestException:
        return False


def asegurar_tienda_local() -> None:
    """Si la tienda no esta corriendo, la arranca en segundo plano."""
    if tienda_en_linea():
        return
    from tienda_api import iniciar_en_segundo_plano
    iniciar_en_segundo_plano()
    for _ in range(20):
        if tienda_en_linea():
            return
        time.sleep(0.1)


def buscar_tienda_local(pieza: str) -> dict:
    r = requests.get(f"{TIENDA_URL}/api/piezas", params={"q": pieza}, timeout=TIEMPO_MAX)
    datos = r.json()
    _log(f"RefaccionesMX GET /api/piezas?q={pieza} -> {datos.get('total', 0)} resultados")
    return datos


def pedir_tienda_local(sku: str) -> dict:
    r = requests.post(f"{TIENDA_URL}/api/pedidos", json={"sku": sku}, timeout=TIEMPO_MAX)
    _log(f"RefaccionesMX POST /api/pedidos (sku {sku}) -> HTTP {r.status_code}")
    return {"ok": r.status_code == 201, **r.json()}


def buscar_talleres_api(especialidad: str) -> dict:
    asegurar_tienda_local()
    r = requests.get(f"{TIENDA_URL}/api/talleres", params={"especialidad": especialidad}, timeout=TIEMPO_MAX)
    _log(f"RefaccionesMX GET /api/talleres?especialidad={especialidad} -> HTTP {r.status_code}")
    if r.status_code == 404:
        return {"error": VERSION_VIEJA}
    return r.json()


def cancelar_pedido_api(folio: int) -> dict:
    asegurar_tienda_local()
    r = requests.post(f"{TIENDA_URL}/api/pedidos/{folio}/cancelar", timeout=TIEMPO_MAX)
    _log(f"RefaccionesMX POST /api/pedidos/{folio}/cancelar -> HTTP {r.status_code}")
    return {"ok": r.ok, "http": r.status_code, **r.json()}


def cancelar_cita_api(folio: int) -> dict:
    asegurar_tienda_local()
    r = requests.post(f"{TIENDA_URL}/api/citas/{folio}/cancelar", timeout=TIEMPO_MAX)
    _log(f"RefaccionesMX POST /api/citas/{folio}/cancelar -> HTTP {r.status_code}")
    return {"ok": r.ok, "http": r.status_code, **r.json()}


def crear_cita_api(taller_id: str, fecha_hora: str, motivo: str) -> dict:
    asegurar_tienda_local()
    r = requests.post(f"{TIENDA_URL}/api/citas", timeout=TIEMPO_MAX,
                      json={"taller_id": taller_id, "fecha_hora": fecha_hora, "motivo": motivo})
    _log(f"RefaccionesMX POST /api/citas ({taller_id} {fecha_hora}) -> HTTP {r.status_code}")
    if r.status_code == 404 and "json" not in r.headers.get("Content-Type", ""):
        return {"ok": False, "error": VERSION_VIEJA}
    return {"ok": r.status_code == 201, **r.json()}


# ---------------------------------------------------------------------- #
# 2. eBay
# ---------------------------------------------------------------------- #
_token_ebay = {"valor": None, "expira": 0.0}


def _clave(nombre: str) -> str:
    """Lee la clave quitando espacios y comillas que se cuelan al pegarla en la terminal."""
    return os.environ.get(nombre, "").strip().strip('"').strip()


def ebay_configurado() -> bool:
    return bool(_clave("EBAY_CLIENT_ID") and _clave("EBAY_CLIENT_SECRET"))


def claves_de_sandbox() -> bool:
    """Las claves de Sandbox traen 'SBX'; las de Production traen 'PRD'."""
    return "SBX" in _clave("EBAY_CLIENT_ID") or _clave("EBAY_CLIENT_SECRET").startswith("SBX")


def _token_de_ebay() -> str:
    """OAuth 'client credentials': cambia tus claves por un token temporal."""
    if claves_de_sandbox():
        raise ValueError("Esas claves son de SANDBOX (traen 'SBX'). Usa el App ID y Cert ID de "
                         "PRODUCTION (traen 'PRD') de https://developer.ebay.com/my/keys")
    if _token_ebay["valor"] and time.time() < _token_ebay["expira"]:
        return _token_ebay["valor"]
    credenciales = f"{_clave('EBAY_CLIENT_ID')}:{_clave('EBAY_CLIENT_SECRET')}"
    r = requests.post(
        EBAY_TOKEN_URL,
        headers={"Content-Type": "application/x-www-form-urlencoded",
                 "Authorization": "Basic " + base64.b64encode(credenciales.encode()).decode()},
        data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"},
        timeout=TIEMPO_MAX,
    )
    r.raise_for_status()
    datos = r.json()
    _token_ebay.update(valor=datos["access_token"], expira=time.time() + datos.get("expires_in", 7200) - 60)
    return _token_ebay["valor"]


def buscar_ebay(pieza: str, carro: dict | None, limite: int = 3) -> dict:
    if not ebay_configurado():
        _log("eBay: no configurado (faltan EBAY_CLIENT_ID / EBAY_CLIENT_SECRET)")
        return {"disponible": False,
                "nota": "eBay no esta configurado (faltan EBAY_CLIENT_ID y EBAY_CLIENT_SECRET)."}
    consulta = pieza_en_ingles(pieza)
    if carro:
        consulta = f"{consulta} {carro['anio']} {carro['marca']} {carro['modelo']}"
    try:
        r = requests.get(
            EBAY_BUSQUEDA_URL,
            headers={"Authorization": f"Bearer {_token_de_ebay()}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"},
            params={"q": consulta, "category_ids": EBAY_CATEGORIA_AUTOPARTES, "limit": 20},
            timeout=TIEMPO_MAX,
        )
        r.raise_for_status()
    except requests.RequestException as e:
        _log(f"eBay: ERROR {_detalle_error(e)}")
        return {"disponible": False, "nota": f"eBay no respondio: {_detalle_error(e)}"}
    except ValueError as e:  # claves de Sandbox
        _log(f"eBay: ERROR {e}")
        return {"disponible": False, "nota": str(e)}

    cambio = tipo_de_cambio()
    resultados = []
    for item in r.json().get("itemSummaries", []):
        titulo = item["title"].lower()
        if "price" not in item or any(a in titulo and a not in consulta.lower() for a in ACCESORIOS):
            continue  # accesorio, no la pieza que se busca
        if len(resultados) == limite:
            break
        usd = float(item["price"]["value"])
        resultados.append({"titulo": item["title"], "precio_usd": usd,
                           "precio_mxn_aprox": round(usd * cambio) if cambio else None,
                           "condicion": item.get("condition"), "url": item.get("itemWebUrl")})
    _log(f"eBay GET /buy/browse/v1/item_summary/search?q={consulta} -> {len(resultados)} resultados")
    return {"disponible": True, "busqueda": consulta, "tipo_de_cambio": cambio, "resultados": resultados,
            "nota": "Precios de eBay EE.UU.; no incluyen envio ni impuestos de importacion."}


# ---------------------------------------------------------------------- #
# 3. Tipo de cambio
# ---------------------------------------------------------------------- #
_cambio = {"valor": None}


def tipo_de_cambio() -> float | None:
    if _cambio["valor"] is None:
        try:
            _cambio["valor"] = requests.get(CAMBIO_URL, timeout=TIEMPO_MAX).json()["rates"]["MXN"]
            _log(f"Frankfurter: 1 USD = {_cambio['valor']} MXN")
        except (requests.RequestException, KeyError, ValueError):
            return None
    return _cambio["valor"]
