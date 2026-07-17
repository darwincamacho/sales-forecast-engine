import os

from dotenv import load_dotenv

load_dotenv()


def get_required_env(name: str) -> str:
    """Obtiene una variable obligatoria del archivo .env."""
    value = os.getenv(name)

    if not value:
        raise ValueError(
            f"La variable de entorno '{name}' no está configurada."
        )

    return value


SQL_SERVER = get_required_env("SQL_SERVER")
SQL_DATABASE = get_required_env("SQL_DATABASE")
SQL_USERNAME = get_required_env("SQL_USERNAME")
SQL_PASSWORD = get_required_env("SQL_PASSWORD")
SQL_DRIVER = os.getenv(
    "SQL_DRIVER",
    "ODBC Driver 18 for SQL Server",
)

BITEL_TABLE_NAME = os.getenv(
    "BITEL_TABLE_NAME",
    "dbo.ZRP_PRODUCCION_GESTOR_BITEL",
)

BITEL_CAMPAIGN_FILTER = os.getenv(
    "BITEL_CAMPAIGN_FILTER",
    "BITEL VENTAS",
)