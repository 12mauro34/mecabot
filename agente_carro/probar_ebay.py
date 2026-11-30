"""
Prueba rapida de la API de eBay (sin el agente ni el modelo).

En la MISMA ventana de CMD donde pusiste las claves:
    set EBAY_CLIENT_ID=...
    set EBAY_CLIENT_SECRET=...
    python probar_ebay.py
"""

import os
import sys

import tiendas


def main() -> None:
    print("1) Claves en la terminal:")
    for nombre in ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET"):
        crudo = os.environ.get(nombre, "")
        valor = tiendas._clave(nombre)
        # Solo mostramos el inicio, nunca la clave completa
        print(f"   {nombre}: {'OK (' + valor[:8] + '...)' if valor else 'FALTA'}")
        if crudo != valor:
            print(f"   (tenia espacios o comillas de mas; el programa ya los quita solo)")
    if not tiendas.ebay_configurado():
        sys.exit("\nFaltan claves. Ponlas con 'set' en esta misma ventana y vuelve a correr esto.")
    if tiendas.claves_de_sandbox():
        sys.exit("\nEsas claves son de SANDBOX (traen 'SBX'). Necesitas las de PRODUCTION (traen 'PRD'):\n"
                 "https://developer.ebay.com/my/keys  -> seccion Production -> App ID y Cert ID")

    print("\n2) Pidiendo token a eBay (OAuth)...")
    try:
        tiendas._token_de_ebay()
        print("   OK, eBay acepto tus claves.")
    except tiendas.requests.RequestException as e:
        detalle = tiendas._detalle_error(e)
        print(f"   ERROR: {detalle}")
        if "invalid_client" in detalle or "401" in detalle:
            print("   -> Las claves estan mal copiadas o son de Sandbox. Usa App ID y Cert ID de PRODUCTION.")
        sys.exit(1)

    print("\n3) Buscando 'alternador' para un Nissan Versa 2018...")
    resultado = tiendas.buscar_ebay("alternador", {"marca": "Nissan", "modelo": "Versa", "anio": 2018})
    if not resultado["disponible"]:
        sys.exit(f"   ERROR: {resultado['nota']}")
    for item in resultado["resultados"]:
        print(f"   - {item['titulo'][:70]}")
        print(f"     ${item['precio_usd']} USD  (~${item['precio_mxn_aprox']} MXN)  {item['url']}")
    if not resultado["resultados"]:
        print("   eBay respondio bien pero sin resultados para esa busqueda.")
    print("\nListo: eBay funciona. Ahora corre: python agente.py --escenario electrico")


if __name__ == "__main__":
    main()
