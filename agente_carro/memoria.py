"""
MEMORIA: almacenamiento permanente en SQLite.

Guarda el carro, las reparaciones, los cambios de aceite y las compras, para
que el agente "se acuerde" aunque cierres el programa.
"""

import json
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path

RUTA_DB = Path(os.environ.get("MEMORIA_DB") or Path(__file__).with_name("memoria_carro.db"))


class Memoria:
    def __init__(self, ruta: Path = RUTA_DB):
        # check_same_thread=False: la interfaz web usa la memoria desde varios hilos
        self.con = sqlite3.connect(ruta, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(
            """
            CREATE TABLE IF NOT EXISTS vehiculo (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                marca TEXT, modelo TEXT, anio INTEGER, km INTEGER
            );
            CREATE TABLE IF NOT EXISTS reparaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT, km INTEGER, descripcion TEXT, codigo TEXT, costo REAL
            );
            CREATE TABLE IF NOT EXISTS cambios_aceite (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT, km INTEGER, tipo_aceite TEXT
            );
            CREATE TABLE IF NOT EXISTS compras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT, pieza TEXT, marca TEXT, tienda TEXT, precio REAL
            );
            CREATE TABLE IF NOT EXISTS citas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folio INTEGER, taller TEXT, telefono TEXT, fecha_hora TEXT, motivo TEXT
            );
            CREATE TABLE IF NOT EXISTS conversaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT, titulo TEXT
            );
            CREATE TABLE IF NOT EXISTS mensajes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversacion_id INTEGER, fecha TEXT, rol TEXT, texto TEXT, pasos TEXT
            );
            """
        )
        self.con.commit()

    # ---- vehiculo ---------------------------------------------------------
    def guardar_vehiculo(self, marca: str, modelo: str, anio: int, km: int) -> None:
        self.con.execute(
            "INSERT OR REPLACE INTO vehiculo (id, marca, modelo, anio, km) VALUES (1, ?, ?, ?, ?)",
            (marca, modelo, anio, km),
        )
        self.con.commit()

    def vehiculo(self) -> dict | None:
        fila = self.con.execute("SELECT marca, modelo, anio, km FROM vehiculo WHERE id = 1").fetchone()
        return dict(fila) if fila else None

    def actualizar_km(self, km: int) -> None:
        self.con.execute("UPDATE vehiculo SET km = ? WHERE id = 1", (km,))
        self.con.commit()

    # ---- reparaciones -----------------------------------------------------
    def registrar_reparacion(self, descripcion: str, km: int, codigo: str = "", costo: float = 0) -> None:
        self.con.execute(
            "INSERT INTO reparaciones (fecha, km, descripcion, codigo, costo) VALUES (?, ?, ?, ?, ?)",
            (date.today().isoformat(), km, descripcion, codigo, costo),
        )
        self.con.commit()

    def reparaciones(self) -> list[dict]:
        filas = self.con.execute("SELECT fecha, km, descripcion, codigo, costo FROM reparaciones ORDER BY id")
        return [dict(f) for f in filas]

    # ---- aceite -----------------------------------------------------------
    def registrar_cambio_aceite(self, km: int, tipo_aceite: str) -> None:
        self.con.execute(
            "INSERT INTO cambios_aceite (fecha, km, tipo_aceite) VALUES (?, ?, ?)",
            (date.today().isoformat(), km, tipo_aceite),
        )
        self.con.commit()

    def ultimo_cambio_aceite(self) -> dict | None:
        fila = self.con.execute(
            "SELECT fecha, km, tipo_aceite FROM cambios_aceite ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(fila) if fila else None

    # ---- compras ----------------------------------------------------------
    def registrar_compra(self, pieza: str, marca: str, tienda: str, precio: float) -> None:
        self.con.execute(
            "INSERT INTO compras (fecha, pieza, marca, tienda, precio) VALUES (?, ?, ?, ?, ?)",
            (date.today().isoformat(), pieza, marca, tienda, precio),
        )
        self.con.commit()

    # ---- citas con mecanicos ---------------------------------------------
    def registrar_cita(self, folio: int, taller: str, telefono: str, fecha_hora: str, motivo: str) -> None:
        self.con.execute(
            "INSERT INTO citas (folio, taller, telefono, fecha_hora, motivo) VALUES (?, ?, ?, ?, ?)",
            (folio, taller, telefono, fecha_hora, motivo),
        )
        self.con.commit()

    def citas(self) -> list[dict]:
        filas = self.con.execute("SELECT folio, taller, telefono, fecha_hora, motivo FROM citas ORDER BY id")
        return [dict(f) for f in filas]

    def compras(self) -> list[dict]:
        filas = self.con.execute("SELECT fecha, pieza, marca, tienda, precio FROM compras ORDER BY id")
        return [dict(f) for f in filas]

    def cambios_aceite(self) -> list[dict]:
        filas = self.con.execute("SELECT fecha, km, tipo_aceite FROM cambios_aceite ORDER BY id")
        return [dict(f) for f in filas]

    # ---- conversaciones (lo que se ha hablado con el agente) --------------
    def nueva_conversacion(self, primer_mensaje: str) -> int:
        titulo = primer_mensaje.strip().replace("\n", " ")
        titulo = titulo[:60] + ("..." if len(titulo) > 60 else "")
        cursor = self.con.execute("INSERT INTO conversaciones (fecha, titulo) VALUES (?, ?)",
                                  (datetime.now().isoformat(timespec="minutes"), titulo))
        self.con.commit()
        return cursor.lastrowid

    def guardar_mensaje(self, conversacion_id: int, rol: str, texto: str, pasos: list | None = None) -> None:
        self.con.execute(
            "INSERT INTO mensajes (conversacion_id, fecha, rol, texto, pasos) VALUES (?, ?, ?, ?, ?)",
            (conversacion_id, datetime.now().isoformat(timespec="minutes"), rol, texto,
             json.dumps(pasos or [], ensure_ascii=False)),
        )
        self.con.commit()

    def conversaciones(self) -> list[dict]:
        filas = self.con.execute(
            "SELECT c.id, c.fecha, c.titulo, COUNT(m.id) AS mensajes FROM conversaciones c "
            "LEFT JOIN mensajes m ON m.conversacion_id = c.id GROUP BY c.id ORDER BY c.id DESC")
        return [dict(f) for f in filas]

    def mensajes(self, conversacion_id: int) -> list[dict]:
        filas = self.con.execute(
            "SELECT fecha, rol, texto, pasos FROM mensajes WHERE conversacion_id = ? ORDER BY id",
            (conversacion_id,))
        return [{**dict(f), "pasos": json.loads(f["pasos"] or "[]")} for f in filas]
