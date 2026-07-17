from contextlib import contextmanager
from urllib.parse import quote_plus

import pyodbc

from src.config import (
    SQL_DATABASE,
    SQL_DRIVER,
    SQL_PASSWORD,
    SQL_SERVER,
    SQL_USERNAME,
)


def build_connection_string() -> str:
    """Construye la cadena de conexión para SQL Server."""
    return (
        f"DRIVER={{{SQL_DRIVER}}};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DATABASE};"
        f"UID={SQL_USERNAME};"
        f"PWD={SQL_PASSWORD};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=30;"
    )


@contextmanager
def get_connection():
    """Abre y cierra de forma segura una conexión con SQL Server."""
    connection = None

    try:
        connection = pyodbc.connect(build_connection_string())
        yield connection
    except pyodbc.Error as error:
        raise ConnectionError(
            f"No fue posible conectar con SQL Server: {error}"
        ) from error
    finally:
        if connection is not None:
            connection.close()


def test_connection() -> None:
    """Ejecuta una consulta mínima para validar la conexión."""
    query = """
        SELECT
            DB_NAME() AS database_name,
            GETDATE() AS server_datetime;
    """

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(query)
        row = cursor.fetchone()

    print("Conexión correcta.")
    print(f"Base de datos: {row.database_name}")
    print(f"Fecha del servidor: {row.server_datetime}")


if __name__ == "__main__":
    test_connection()