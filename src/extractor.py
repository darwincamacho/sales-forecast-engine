from datetime import date

import pandas as pd

from src.config import BITEL_CAMPAIGN_FILTER, BITEL_TABLE_NAME
from src.database import get_connection


def extract_bitel_history(
    start_date: date,
    end_date: date,
) -> pd.DataFrame:
    """
    Extrae el histórico de producción de Bitel.

    end_date se considera inclusive.
    """

    query = f"""
        SELECT
            DNI,
            FECHA,
            HORA,
            NOMBRES_BD,
            SUPERVISOR,
            Campaña,
            T_LOGIN,
            T_PAUSA,
            T_ESPERA,
            T_DISPONIBLE,
            T_HABLADO,
            T_ACW,
            HORAS_PROGRAMADAS,
            Q_LLA,
            Q_CET,
            Q_CTNR,
            Q_CTR,
            Q_NOC,
            Q_ACEPTA,
            Q_VENTA,
            Q_DIAS_TRABAJADOS
        FROM {BITEL_TABLE_NAME}
        WHERE FECHA >= ?
          AND FECHA < DATEADD(DAY, 1, ?)
          AND Campaña = ?;
    """

    parameters = (
        start_date,
        end_date,
        BITEL_CAMPAIGN_FILTER,
    )

    with get_connection() as connection:
        dataframe = pd.read_sql_query(
            query,
            connection,
            params=parameters,
        )

    dataframe["FECHA"] = pd.to_datetime(
        dataframe["FECHA"],
        errors="coerce",
    )

    return dataframe


def extract_bitel_sales_history(
    start_date: date,
    end_date: date,
) -> pd.DataFrame:
    """
    Extrae el histórico de ventas registradas de Bitel.

    Cada registro de ZTBL_CRM_VENTAS_BITEL se considera una venta bruta.
    """

    query = """
        SELECT
            CODIGO_USUARIO,
            identificador AS DNI_CLIENTE,
            FECHA,
            FECHA_HORA_LLAMADA,
            FECMES,
            tipo_venta,
            1 AS Q_VENTA
        FROM dbo.ZTBL_CRM_VENTAS_BITEL
        WHERE FECHA >= ?
          AND FECHA < DATEADD(DAY, 1, ?);
    """

    with get_connection() as connection:
        dataframe = pd.read_sql_query(
            query,
            connection,
            params=(start_date, end_date),
        )

    dataframe["FECHA"] = pd.to_datetime(
        dataframe["FECHA"],
        errors="coerce",
    )

    dataframe["FECHA_HORA_LLAMADA"] = pd.to_datetime(
        dataframe["FECHA_HORA_LLAMADA"],
        errors="coerce",
    )

    return dataframe