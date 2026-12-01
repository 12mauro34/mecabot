"""
MEMORIA: almacenamiento permanente en SQLite.

Es un GARAJE: puede guardar varios carros. Uno es el "carro activo" (con el que
trabaja el agente) y cada reparacion, cambio de aceite, compra, cita y
conversacion queda ligada a su carro, para que el agente "se acuerde" de cada
uno aunque cierres el programa.
"""

import json
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path

RUTA_DB = Path(os.environ.get("MEMORIA_DB") or Path(__file__).with_name("memoria_carro.db"))

# Tablas cuyos registros pertenecen a un carro
TABLAS_DEL_CARRO = ("reparaciones", "cambios_aceite", "compras", "citas", "conversaciones")


class Memoria:
    def __init__(self, ruta: Path = RUTA_DB):
        # check_same_thread=False: la interfaz web usa la memoria desde varios hilos
        self.con = sqlite3.connect(ruta, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(
            """
            CREATE TABLE IF NOT EXISTS vehiculos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                marca TEXT, modelo TEXT, anio INTEGER, km INTEGER
            );
            CREATE TABLE IF NOT EXISTS ajustes (clave TEXT PRIMARY KEY, valor TEXT);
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
        self._migrar_version_de_un_carro()
        self.con.commit()

    def _migrar_version_de_un_carro(self) -> None:
        """Las versiones anteriores guardaban un solo carro (tabla 'vehiculo').
        Lo pasa al garaje y le asigna todo lo que ya estaba guardado."""
        for tabla in TABLAS_DEL_CARRO:
            columnas = {c["name"] for c in self.con.execute(f"PRAGMA table_info({tabla})")}
            if "vehiculo_id" not in columnas:
                self.con.execute(f"ALTER TABLE {tabla} ADD COLUMN vehiculo_id INTEGER")
        for tabla, columna in (("compras", "folio INTEGER"), ("compras", "estado TEXT"), ("citas", "estado TEXT")):
            columnas = {c["name"] for c in self.con.execute(f"PRAGMA table_info({tabla})")}
            if columna.split()[0] not in columnas:
                self.con.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna}")
        viejo = self.con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'vehiculo'").fetchone()
        if not viejo:
            return
        fila = self.con.execute("SELECT marca, modelo, anio, km FROM vehiculo WHERE id = 1").fetchone()
        if fila:
            cursor = self.con.execute("INSERT INTO vehiculos (marca, modelo, anio, km) VALUES (?, ?, ?, ?)",
                                      tuple(fila))
            for tabla in TABLAS_DEL_CARRO:
                self.con.execute(f"UPDATE {tabla} SET vehiculo_id = ? WHERE vehiculo_id IS NULL",
                                 (cursor.lastrowid,))
            self._guardar_ajuste("vehiculo_activo", cursor.lastrowid)
        self.con.execute("DROP TABLE vehiculo")

    # ---- ajustes ----------------------------------------------------------
    def _guardar_ajuste(self, clave: str, valor) -> None:
        self.con.execute("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
                         (clave, None if valor is None else str(valor)))
        self.con.commit()

    def _activo_id(self) -> int | None:
        fila = self.con.execute("SELECT valor FROM ajustes WHERE clave = 'vehiculo_activo'").fetchone()
        return int(fila["valor"]) if fila and fila["valor"] else None

    # ---- garaje -----------------------------------------------------------
    def guardar_vehiculo(self, marca: str, modelo: str, anio: int, km: int) -> None:
        """Si el carro ya esta en el garaje (misma marca, modelo y anio) lo actualiza;
        si no, lo agrega. En los dos casos queda como carro activo."""
        fila = self.con.execute(
            "SELECT id FROM vehiculos WHERE lower(marca) = lower(?) AND lower(modelo) = lower(?) AND anio = ?",
            (marca, modelo, anio)).fetchone()
        if fila:
            vehiculo_id = fila["id"]
            self.con.execute("UPDATE vehiculos SET km = ? WHERE id = ?", (km, vehiculo_id))
        else:
            vehiculo_id = self.con.execute("INSERT INTO vehiculos (marca, modelo, anio, km) VALUES (?, ?, ?, ?)",
                                           (marca, modelo, anio, km)).lastrowid
        self._guardar_ajuste("vehiculo_activo", vehiculo_id)

    def vehiculo(self) -> dict | None:
        """El carro activo (con el que esta trabajando el agente)."""
        vehiculo_id = self._activo_id()
        if vehiculo_id is None:
            return None
        fila = self.con.execute("SELECT id, marca, modelo, anio, km FROM vehiculos WHERE id = ?",
                                (vehiculo_id,)).fetchone()
        return dict(fila) if fila else None

    def vehiculos(self) -> list[dict]:
        filas = self.con.execute("SELECT id, marca, modelo, anio, km FROM vehiculos ORDER BY id")
        return [dict(f) for f in filas]

    def activar_vehiculo(self, vehiculo_id: int | None) -> None:
        """Cambia de carro. None = ninguno (para registrar uno nuevo)."""
        if vehiculo_id is not None and not self.con.execute(
                "SELECT 1 FROM vehiculos WHERE id = ?", (vehiculo_id,)).fetchone():
            raise ValueError("Ese carro no esta en el garaje")
        self._guardar_ajuste("vehiculo_activo", vehiculo_id)

    def actualizar_km(self, km: int) -> None:
        self.con.execute("UPDATE vehiculos SET km = ? WHERE id = ?", (km, self._activo_id()))
        self.con.commit()

    def _del_carro(self, consulta: str, tabla: str) -> list[dict]:
        filas = self.con.execute(f"{consulta} FROM {tabla} WHERE vehiculo_id IS ? ORDER BY id",
                                 (self._activo_id(),))
        return [dict(f) for f in filas]

    # ---- reparaciones -----------------------------------------------------
    def registrar_reparacion(self, descripcion: str, km: int, codigo: str = "", costo: float = 0) -> None:
        self.con.execute(
            "INSERT INTO reparaciones (fecha, km, descripcion, codigo, costo, vehiculo_id) VALUES (?, ?, ?, ?, ?, ?)",
            (date.today().isoformat(), km, descripcion, codigo, costo, self._activo_id()),
        )
        self.con.commit()

    def reparaciones(self) -> list[dict]:
        return self._del_carro("SELECT fecha, km, descripcion, codigo, costo", "reparaciones")

    # ---- aceite -----------------------------------------------------------
    def registrar_cambio_aceite(self, km: int, tipo_aceite: str) -> None:
        self.con.execute(
            "INSERT INTO cambios_aceite (fecha, km, tipo_aceite, vehiculo_id) VALUES (?, ?, ?, ?)",
            (date.today().isoformat(), km, tipo_aceite, self._activo_id()),
        )
        self.con.commit()

    def cambios_aceite(self) -> list[dict]:
        return self._del_carro("SELECT fecha, km, tipo_aceite", "cambios_aceite")

    def ultimo_cambio_aceite(self) -> dict | None:
        cambios = self.cambios_aceite()
        return cambios[-1] if cambios else None

    # ---- compras ----------------------------------------------------------
    def registrar_compra(self, pieza: str, marca: str, tienda: str, precio: float, folio: int | None = None) -> None:
        self.con.execute(
            "INSERT INTO compras (fecha, pieza, marca, tienda, precio, vehiculo_id, folio, estado) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'activa')",
            (date.today().isoformat(), pieza, marca, tienda, precio, self._activo_id(), folio),
        )
        self.con.commit()

    def compras(self) -> list[dict]:
        return self._del_carro("SELECT fecha, pieza, marca, tienda, precio, folio, "
                               "COALESCE(estado, 'activa') AS estado", "compras")

    def _cancelar(self, tabla: str, folio: int) -> bool:
        """Marca como cancelada la compra o cita con ese folio (del carro activo). La deja en el historial."""
        fila = self.con.execute(
            f"SELECT id FROM {tabla} WHERE folio = ? AND vehiculo_id IS ? AND COALESCE(estado, 'activa') = 'activa' "
            f"ORDER BY id DESC LIMIT 1", (folio, self._activo_id())).fetchone()
        if not fila:
            return False
        self.con.execute(f"UPDATE {tabla} SET estado = 'cancelada' WHERE id = ?", (fila["id"],))
        self.con.commit()
        return True

    def cancelar_compra(self, folio: int) -> bool:
        return self._cancelar("compras", folio)

    def cancelar_cita(self, folio: int) -> bool:
        return self._cancelar("citas", folio)

    # ---- citas con mecanicos ---------------------------------------------
    def registrar_cita(self, folio: int, taller: str, telefono: str, fecha_hora: str, motivo: str) -> None:
        self.con.execute(
            "INSERT INTO citas (folio, taller, telefono, fecha_hora, motivo, vehiculo_id, estado) "
            "VALUES (?, ?, ?, ?, ?, ?, 'activa')",
            (folio, taller, telefono, fecha_hora, motivo, self._activo_id()),
        )
        self.con.commit()

    def citas(self) -> list[dict]:
        return self._del_carro("SELECT folio, taller, telefono, fecha_hora, motivo, "
                               "COALESCE(estado, 'activa') AS estado", "citas")

    # ---- conversaciones (lo que se ha hablado con el agente) --------------
    def nueva_conversacion(self, primer_mensaje: str) -> int:
        titulo = primer_mensaje.strip().replace("\n", " ")
        titulo = titulo[:60] + ("..." if len(titulo) > 60 else "")
        cursor = self.con.execute("INSERT INTO conversaciones (fecha, titulo, vehiculo_id) VALUES (?, ?, ?)",
                                  (datetime.now().isoformat(timespec="minutes"), titulo, self._activo_id()))
        self.con.commit()
        return cursor.lastrowid

    def ligar_conversacion(self, conversacion_id: int) -> None:
        """La conversacion queda con el carro activo (por si se registro un carro a media platica)."""
        self.con.execute("UPDATE conversaciones SET vehiculo_id = ? WHERE id = ?",
                         (self._activo_id(), conversacion_id))
        self.con.commit()

    def carro_de_conversacion(self, conversacion_id: int) -> int | None:
        fila = self.con.execute("SELECT vehiculo_id FROM conversaciones WHERE id = ?",
                                (conversacion_id,)).fetchone()
        return fila["vehiculo_id"] if fila else None

    def borrar_conversacion(self, conversacion_id: int) -> None:
        """Borra la platica (sus mensajes). Lo que se guardo del carro (compras, citas...) se queda."""
        self.con.execute("DELETE FROM mensajes WHERE conversacion_id = ?", (conversacion_id,))
        self.con.execute("DELETE FROM conversaciones WHERE id = ?", (conversacion_id,))
        self.con.commit()

    def guardar_mensaje(self, conversacion_id: int, rol: str, texto: str, pasos: list | None = None) -> None:
        self.con.execute(
            "INSERT INTO mensajes (conversacion_id, fecha, rol, texto, pasos) VALUES (?, ?, ?, ?, ?)",
            (conversacion_id, datetime.now().isoformat(timespec="minutes"), rol, texto,
             json.dumps(pasos or [], ensure_ascii=False)),
        )
        self.con.commit()

    def conversaciones(self) -> list[dict]:
        filas = self.con.execute(
            "SELECT c.id, c.fecha, c.titulo, c.vehiculo_id, "
            "v.marca || ' ' || v.modelo || ' ' || v.anio AS carro, COUNT(m.id) AS mensajes "
            "FROM conversaciones c LEFT JOIN mensajes m ON m.conversacion_id = c.id "
            "LEFT JOIN vehiculos v ON v.id = c.vehiculo_id GROUP BY c.id ORDER BY c.id DESC")
        return [dict(f) for f in filas]

    def mensajes(self, conversacion_id: int) -> list[dict]:
        filas = self.con.execute(
            "SELECT fecha, rol, texto, pasos FROM mensajes WHERE conversacion_id = ? ORDER BY id",
            (conversacion_id,))
        return [{**dict(f), "pasos": json.loads(f["pasos"] or "[]")} for f in filas]
