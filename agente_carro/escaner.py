"""
SENSORES: escaner OBD-II simulado.

Un escaner real (adaptador ELM327) se conecta al puerto OBD-II del carro y
entrega los codigos de falla y datos en vivo (RPM, temperatura, voltaje...).
Aqui lo simulamos con "escenarios" para poder probar sin carro.

Para usar un escaner real despues, solo hay que crear una clase EscanerReal
con los mismos metodos (leer_codigos, leer_datos_en_vivo) usando la libreria
`python-OBD` (pip install obd) y cambiarla en agente.py.
"""

import random

# Cada escenario es un "carro" con distintas fallas.
ESCENARIOS = {
    "sano": {
        "codigos": [],
        "datos": {"rpm_ralenti": 750, "temp_motor_c": 90, "voltaje_bateria": 14.2, "nivel_gasolina_pct": 60},
    },
    "falla_encendido": {
        "codigos": ["P0301", "P0300"],
        "datos": {"rpm_ralenti": 620, "temp_motor_c": 91, "voltaje_bateria": 14.1, "nivel_gasolina_pct": 45},
    },
    "mezcla_pobre": {
        "codigos": ["P0171", "P0442"],
        "datos": {"rpm_ralenti": 810, "temp_motor_c": 89, "voltaje_bateria": 14.0, "nivel_gasolina_pct": 30},
    },
    "catalizador": {
        "codigos": ["P0420"],
        "datos": {"rpm_ralenti": 760, "temp_motor_c": 92, "voltaje_bateria": 14.3, "nivel_gasolina_pct": 70},
    },
    "electrico": {
        "codigos": ["P0562", "P0128"],
        "datos": {"rpm_ralenti": 740, "temp_motor_c": 72, "voltaje_bateria": 11.6, "nivel_gasolina_pct": 55},
    },
    "sobrecalentamiento": {
        "codigos": ["P0217", "P0480"],
        "datos": {"rpm_ralenti": 780, "temp_motor_c": 112, "voltaje_bateria": 14.0, "nivel_gasolina_pct": 40},
    },
    "transmision": {
        "codigos": ["P0730", "P0715"],
        "datos": {"rpm_ralenti": 760, "temp_motor_c": 90, "voltaje_bateria": 14.1, "nivel_gasolina_pct": 65},
    },
    "frenos_abs": {
        "codigos": ["C0035"],
        "datos": {"rpm_ralenti": 750, "temp_motor_c": 89, "voltaje_bateria": 14.2, "nivel_gasolina_pct": 50},
    },
    "sensores_motor": {
        "codigos": ["P0335", "P0340", "P0101"],
        "datos": {"rpm_ralenti": 690, "temp_motor_c": 88, "voltaje_bateria": 13.9, "nivel_gasolina_pct": 35},
    },
}


class EscanerSimulado:
    def __init__(self, escenario: str | None = None):
        if escenario is None:
            escenario = random.choice(list(ESCENARIOS))
        if escenario not in ESCENARIOS:
            raise ValueError(f"Escenario '{escenario}' no existe. Opciones: {', '.join(ESCENARIOS)}")
        self.escenario = escenario
        self.codigos_borrados = False

    def leer_codigos(self) -> list[str]:
        """Codigos de falla (DTC) guardados en la computadora del carro."""
        if self.codigos_borrados:
            return []
        return list(ESCENARIOS[self.escenario]["codigos"])

    def leer_datos_en_vivo(self) -> dict:
        """Lecturas de sensores en este momento (con un poco de ruido)."""
        datos = dict(ESCENARIOS[self.escenario]["datos"])
        datos["rpm_ralenti"] += random.randint(-20, 20)
        datos["voltaje_bateria"] = round(datos["voltaje_bateria"] + random.uniform(-0.1, 0.1), 2)
        return datos

    def borrar_codigos(self) -> None:
        """Como en un escaner real: apaga el 'check engine' despues de reparar."""
        self.codigos_borrados = True
