# Título: Persistencia relacional con SQLite
# Autor: Roberto Gael Torres Cervantes
# Fecha: 01/12/2026
# Descripción: Único módulo con sqlite3 y pandas; esquema normalizado y JOIN
"""Capa de datos del Proyecto 4 (reemplaza a io_handler.py y al CSV).

Toda la lógica de sqlite3 y pandas vive aquí. Los errores de SQLite se
convierten en ValueError (dato inválido) o RuntimeError (falla de la
base) para que app.py los notifique sin importar sqlite3.
"""

import sqlite3
from collections.abc import Iterable
from contextlib import closing
from pathlib import Path

import pandas as pd

from grafos import Grafo

RUTA_DB = Path(__file__).with_name("nodos.db")
RUTA_CSV = Path(__file__).with_name("nodos.csv")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS nodos (
    id_nodo INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre  TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS conexiones (
    id_conexion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_origen   INTEGER NOT NULL,
    id_destino  INTEGER NOT NULL,
    peso        REAL NOT NULL CHECK(peso > 0),
    FOREIGN KEY (id_origen)  REFERENCES nodos(id_nodo),
    FOREIGN KEY (id_destino) REFERENCES nodos(id_nodo),
    CHECK(id_origen <> id_destino)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_conexion_par ON conexiones (
    MIN(id_origen, id_destino), MAX(id_origen, id_destino)
);
"""

CONSULTA_JOIN = """
SELECT o.nombre AS Origen, d.nombre AS Destino, c.peso AS Peso
FROM conexiones AS c
JOIN nodos AS o ON c.id_origen = o.id_nodo
JOIN nodos AS d ON c.id_destino = d.id_nodo
ORDER BY c.id_conexion
"""


def _conectar() -> sqlite3.Connection:
    """Abre la base y activa la verificación de llaves foráneas."""
    conexion = sqlite3.connect(RUTA_DB)
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def inicializar_db() -> None:
    """Crea las tablas normalizadas si todavía no existen."""
    try:
        with closing(_conectar()) as conexion:
            conexion.executescript(ESQUEMA)
    except sqlite3.OperationalError as error:
        raise RuntimeError(f"No se pudo crear la base: {error}") from error
    except sqlite3.DatabaseError as error:
        raise RuntimeError(f"La base está dañada: {error}") from error


def _id_nodo(conexion: sqlite3.Connection, nombre: str) -> int:
    """Devuelve el id del nodo, creándolo si no existe."""
    conexion.execute("INSERT OR IGNORE INTO nodos (nombre) VALUES (?)",
                     (nombre,))
    fila = conexion.execute(
        "SELECT id_nodo FROM nodos WHERE nombre = ?", (nombre,)).fetchone()
    return int(fila[0])


def insertar_conexion(origen: str, destino: str, peso: float) -> None:
    """Valida y registra una conexión (crea los nodos que falten).

    Lanza ValueError si los datos no son válidos o la conexión ya existe,
    y RuntimeError si la base falla.
    """
    origen, destino = origen.strip(), destino.strip()
    if not origen or not destino:
        raise ValueError("Origen y destino no pueden estar vacíos.")
    if origen.lower() == destino.lower():
        raise ValueError("Origen y destino deben ser distintos.")
    if peso <= 0:
        raise ValueError("El peso debe ser mayor que cero.")
    try:
        with closing(_conectar()) as conexion, conexion:
            id_origen = _id_nodo(conexion, origen)
            id_destino = _id_nodo(conexion, destino)
            conexion.execute(
                "INSERT INTO conexiones (id_origen, id_destino, peso) "
                "VALUES (?, ?, ?)", (id_origen, id_destino, peso))
    except sqlite3.IntegrityError as error:
        raise ValueError("Esa conexión ya existe o no es válida.") from error
    except sqlite3.OperationalError as error:
        raise RuntimeError(f"Error operativo en la base: {error}") from error


def obtener_conexiones() -> pd.DataFrame:
    """Lee los tramos con JOIN: columnas Origen, Destino y Peso."""
    try:
        with closing(_conectar()) as conexion:
            return pd.read_sql_query(CONSULTA_JOIN, conexion)
    except sqlite3.OperationalError as error:
        raise RuntimeError(f"No se pudo consultar: {error}") from error
    except pd.errors.DatabaseError as error:
        raise RuntimeError(f"Consulta inválida: {error}") from error


def construir_grafo(tabla: pd.DataFrame) -> Grafo:
    """Arma el Grafo en memoria a partir de la tabla del JOIN."""
    grafo = Grafo()
    for fila in tabla.itertuples(index=False):
        grafo.agregar_arista(str(fila.Origen), str(fila.Destino), fila.Peso)
    return grafo


def importar_csv(ruta: Path = RUTA_CSV) -> int:
    """Carga única del nodos.csv anterior; devuelve las filas leídas."""
    try:
        tabla = pd.read_csv(ruta)
        filas: Iterable[tuple[str, str, float]] = [
            (str(fila.origen), str(fila.destino), float(fila.peso))
            for fila in tabla.itertuples(index=False)]
    except FileNotFoundError as error:
        raise RuntimeError(f"No se encontró {ruta.name}.") from error
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise ValueError(f"{ruta.name} no se puede leer: {error}") from error
    except AttributeError as error:
        raise ValueError("El CSV debe tener origen, destino y "
                         "peso.") from error
    total = 0
    for origen, destino, peso in filas:
        insertar_conexion(origen, destino, peso)
        total += 1
    return total
