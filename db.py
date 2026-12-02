"""Capa de datos (SQLite). Las columnas de variables se generan desde config.VARIABLES."""
import sqlite3
from contextlib import contextmanager

import config

CAMPOS = ["bus_id", "ruta", "ts", "latitud", "longitud"] + list(config.VARIABLES)


@contextmanager
def sesion(ruta):
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def iniciar(ruta):
    columnas = ",\n            ".join(f"{c} REAL" for c in config.VARIABLES)
    with sesion(ruta) as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(f"""
        CREATE TABLE IF NOT EXISTS lecturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_id TEXT NOT NULL,
            ruta TEXT,
            ts TEXT NOT NULL,
            latitud REAL,
            longitud REAL,
            {columnas}
        );
        CREATE INDEX IF NOT EXISTS idx_lecturas_bus_ts ON lecturas(bus_id, ts);
        CREATE TABLE IF NOT EXISTS alertas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_id TEXT NOT NULL,
            ts TEXT NOT NULL,
            variable TEXT NOT NULL,
            valor REAL NOT NULL,
            tipo TEXT NOT NULL,
            umbral REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_alertas_ts ON alertas(ts);
        """)


def guardar_lectura(ruta, lectura, alertas):
    marcas = ",".join("?" * len(CAMPOS))
    with sesion(ruta) as con:
        cur = con.execute(
            f"INSERT INTO lecturas ({','.join(CAMPOS)}) VALUES ({marcas})",
            [lectura.get(c) for c in CAMPOS],
        )
        for variable, valor, tipo, umbral in alertas:
            con.execute(
                "INSERT INTO alertas (bus_id, ts, variable, valor, tipo, umbral) VALUES (?,?,?,?,?,?)",
                (lectura["bus_id"], lectura["ts"], variable, valor, tipo, umbral),
            )
        return cur.lastrowid


def ultimas_por_bus(ruta):
    with sesion(ruta) as con:
        filas = con.execute("""
            SELECT l.* FROM lecturas l
            JOIN (SELECT bus_id, MAX(id) AS mid FROM lecturas GROUP BY bus_id) m ON l.id = m.mid
            ORDER BY l.bus_id
        """).fetchall()
    return [dict(f) for f in filas]


def listar_lecturas(ruta, bus_id=None, desde=None, limite=100):
    sql, params = "SELECT * FROM lecturas WHERE 1=1", []
    if bus_id:
        sql += " AND bus_id = ?"; params.append(bus_id)
    if desde:
        sql += " AND ts >= ?"; params.append(desde)
    sql += " ORDER BY id DESC LIMIT ?"; params.append(limite)
    with sesion(ruta) as con:
        return [dict(f) for f in con.execute(sql, params).fetchall()]


def listar_alertas(ruta, limite=50):
    with sesion(ruta) as con:
        filas = con.execute("SELECT * FROM alertas ORDER BY id DESC LIMIT ?", (limite,)).fetchall()
    return [dict(f) for f in filas]
