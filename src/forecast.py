from datetime import date
import calendar

import pandas as pd

from src.extractor import extract_bitel_sales_history


FERIADOS = [
    date(2026, 7, 23),
    date(2026, 7, 28),
    date(2026, 7, 29),
]


def _get_daily_sales_by_product():

    df = extract_bitel_sales_history(
        start_date=date(2026, 4, 1),
        end_date=date.today(),
    )

    df["tipo_venta"] = (
        df["tipo_venta"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    ventas_diarias = (
        df.groupby(
            ["FECHA", "tipo_venta"],
            as_index=False
        )
        .agg(
            Ventas=("Q_VENTA", "sum")
        )
        .sort_values(["FECHA", "tipo_venta"])
    )

    hoy = pd.Timestamp(date.today())

    ventas_diarias = ventas_diarias[
        ventas_diarias["FECHA"] < hoy
    ]

    return ventas_diarias


def get_daily_sales():

    ventas_por_producto = _get_daily_sales_by_product()

    return (
        ventas_por_producto.groupby("FECHA", as_index=False)
        .agg(
            Ventas=("Ventas", "sum")
        )
        .sort_values("FECHA")
    )


def _calculate_product_forecast(ventas_historicas):

    columnas_proyeccion = ["FECHA", "DIA", "PROYECCION"]

    if ventas_historicas.empty:
        return {
            "ventas_acumuladas": 0,
            "dias_operados": 0,
            "promedio": 0,
            "dias_restantes": 0,
            "proyeccion_restante": 0,
            "forecast": 0,
            "proyeccion_df": pd.DataFrame(
                columns=columnas_proyeccion
            ),
            "validacion_df": pd.DataFrame(
                columns=[
                    "DIA",
                    "PROM_HISTORICO",
                    "PROM_JULIO",
                    "PROM_FINAL",
                ]
            ),
            "ventas_mes_actual": ventas_historicas.copy(),
        }

    ventas_mes_actual = ventas_historicas[
        ventas_historicas["FECHA"].dt.month == date.today().month
    ]

    ventas_acumuladas = ventas_mes_actual["Ventas"].sum()

    dias_operados = len(
        ventas_mes_actual[
            (ventas_mes_actual["FECHA"].dt.weekday != 6)
            & (
                ~ventas_mes_actual["FECHA"]
                .dt.date
                .isin(FERIADOS)
            )
        ]
    )

    promedio = (
        ventas_acumuladas / dias_operados
        if dias_operados
        else 0
    )

    # ===================================
    # Promedio por día de la semana
    # ===================================

    ventas_historicas = ventas_historicas.copy()
    ventas_mes_actual = ventas_mes_actual.copy()

    ventas_historicas["DIA_SEMANA"] = (
        ventas_historicas["FECHA"].dt.day_name()
    )

    ventas_mes_actual["DIA_SEMANA"] = (
        ventas_mes_actual["FECHA"].dt.day_name()
    )

    promedios_historicos = (
        ventas_historicas.groupby("DIA_SEMANA")["Ventas"]
        .mean()
        .to_dict()
    )

    promedios_mes_actual = (
        ventas_mes_actual.groupby("DIA_SEMANA")["Ventas"]
        .mean()
        .to_dict()
    )

    promedio_por_dia = {}
    validacion = []

    for nombre_dia in [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
    ]:

        promedio_historico = promedios_historicos.get(
            nombre_dia,
            promedio
        )

        promedio_mes_actual = promedios_mes_actual.get(
            nombre_dia
        )

        if promedio_mes_actual is None:
            promedio_final = promedio_historico
        else:
            promedio_final = (
                0.70 * promedio_mes_actual
                + 0.30 * promedio_historico
            )

        promedio_por_dia[nombre_dia] = promedio_final

        validacion.append(
            {
                "DIA": nombre_dia,
                "PROM_HISTORICO": round(promedio_historico, 2),
                "PROM_JULIO": (
                    round(promedio_mes_actual, 2)
                    if promedio_mes_actual is not None
                    else None
                ),
                "PROM_FINAL": round(promedio_final, 2),
            }
        )

    validacion_df = pd.DataFrame(
        validacion,
        columns=[
            "DIA",
            "PROM_HISTORICO",
            "PROM_JULIO",
            "PROM_FINAL",
        ]
    )

    # ===================================
    # Proyección día por día
    # ===================================

    proyeccion = []

    today = date.today()

    ultimo_dia = calendar.monthrange(
        today.year,
        today.month
    )[1]

    for dia in range(today.day, ultimo_dia + 1):

        fecha = date(
            today.year,
            today.month,
            dia
        )

        # Domingo
        if fecha.weekday() == 6:
            continue

        # Feriado
        if fecha in FERIADOS:
            continue

        nombre_dia = fecha.strftime("%A")

        venta_esperada = promedio_por_dia.get(
            nombre_dia,
            promedio
        )

        if nombre_dia == "Saturday":
            venta_esperada *= 0.625

        proyeccion.append(
            {
                "FECHA": fecha,
                "DIA": nombre_dia,
                "PROYECCION": round(venta_esperada)
            }
        )

    proyeccion_df = pd.DataFrame(
        proyeccion,
        columns=columnas_proyeccion
    )

    proyeccion_df.attrs["validacion"] = validacion_df

    proyeccion_restante = (
        proyeccion_df["PROYECCION"].sum()
    )

    forecast = (
        ventas_acumuladas
        + proyeccion_restante
    )

    return {
        "ventas_acumuladas": ventas_acumuladas,
        "dias_operados": dias_operados,
        "promedio": promedio,
        "dias_restantes": len(proyeccion_df),
        "proyeccion_restante": proyeccion_restante,
        "forecast": forecast,
        "proyeccion_df": proyeccion_df,
        "validacion_df": validacion_df,
        "ventas_mes_actual": ventas_mes_actual,
    }


def _build_month_panorama(
    ventas_mes_actual,
    proyeccion_df,
):

    historico_mes = (
        ventas_mes_actual[["FECHA", "Ventas"]]
        .rename(columns={"Ventas": "VENTAS"})
        .assign(TIPO="REAL")
        [["FECHA", "TIPO", "VENTAS"]]
    )

    proyeccion_mes = (
        proyeccion_df[["FECHA", "PROYECCION"]]
        .rename(columns={"PROYECCION": "VENTAS"})
        .assign(TIPO="PROYECTADO")
        [["FECHA", "TIPO", "VENTAS"]]
    )

    historico_mes["FECHA"] = pd.to_datetime(
        historico_mes["FECHA"]
    )

    proyeccion_mes["FECHA"] = pd.to_datetime(
        proyeccion_mes["FECHA"]
    )

    return (
        pd.concat(
            [historico_mes, proyeccion_mes],
            ignore_index=True
        )
        .sort_values("FECHA")
        .reset_index(drop=True)
    )


def calculate_forecast():

    ventas_por_producto = _get_daily_sales_by_product()

    ventas_historicas = (
        ventas_por_producto.groupby("FECHA", as_index=False)
        .agg(
            Ventas=("Ventas", "sum")
        )
        .sort_values("FECHA")
    )

    consolidado = _calculate_product_forecast(
        ventas_historicas
    )

    ventas_acumuladas = consolidado["ventas_acumuladas"]
    dias_operados = consolidado["dias_operados"]
    promedio = consolidado["promedio"]
    proyeccion_df = consolidado["proyeccion_df"]
    proyeccion_restante = consolidado["proyeccion_restante"]
    forecast = consolidado["forecast"]
    ventas_mes_actual = consolidado["ventas_mes_actual"]

    panorama_mes = _build_month_panorama(
        ventas_mes_actual,
        proyeccion_df,
    )

    productos = {}

    for tipo_venta in [
        "MIGRA PRE A POS",
        "PORTABILIDAD",
        "MIGRA POS A POS",
    ]:

        ventas_producto = ventas_por_producto[
            ventas_por_producto["tipo_venta"] == tipo_venta
        ][["FECHA", "Ventas"]]

        resultado_producto = _calculate_product_forecast(
            ventas_producto
        )

        panorama_producto = _build_month_panorama(
            resultado_producto["ventas_mes_actual"],
            resultado_producto["proyeccion_df"],
        )

        productos[tipo_venta] = {
            "ventas_acumuladas": (
                resultado_producto["ventas_acumuladas"]
            ),
            "proyeccion_restante": round(
                resultado_producto["proyeccion_restante"]
            ),
            "forecast_fin_mes": round(
                resultado_producto["forecast"]
            ),
            "dias_operados": (
                resultado_producto["dias_operados"]
            ),
            "dias_restantes": (
                resultado_producto["dias_restantes"]
            ),
            "promedio_diario": round(
                resultado_producto["promedio"],
                2
            ),
            "proyeccion_diaria": (
                resultado_producto["proyeccion_df"]
            ),
            "panorama_mes": panorama_producto,
        }

    forecast_migra_pre = productos[
        "MIGRA PRE A POS"
    ]["forecast_fin_mes"]

    productos["MIGRA PRE A POS"].update(
        {
            "meta_contractual": 900,
            "meta_operativa": 600,
            "cumplimiento_contractual_pct": round(
                forecast_migra_pre / 900 * 100,
                2
            ),
            "cumplimiento_operativo_pct": round(
                forecast_migra_pre / 600 * 100,
                2
            ),
        }
    )

    forecast_portabilidad = productos[
        "PORTABILIDAD"
    ]["forecast_fin_mes"]

    productos["PORTABILIDAD"].update(
        {
            "meta": 90,
            "cumplimiento_pct": round(
                forecast_portabilidad / 90 * 100,
                2
            ),
        }
    )

    productos["MIGRA POS A POS"].update(
        {
            "meta": None,
            "cumplimiento_pct": None,
        }
    )

    ventas_acumuladas_productos = sum(
        producto["ventas_acumuladas"]
        for producto in productos.values()
    )

    if ventas_acumuladas_productos != ventas_acumuladas:
        raise ValueError(
            "La suma de ventas acumuladas por producto "
            f"({ventas_acumuladas_productos}) no coincide con "
            f"el consolidado ({ventas_acumuladas})."
        )

    return {
        "ventas_acumuladas": ventas_acumuladas,
        "dias_operados": dias_operados,
        "promedio": round(promedio, 2),
        "dias_restantes": len(proyeccion_df),
        "proyeccion_restante": round(proyeccion_restante),
        "forecast": round(forecast),
        "detalle": proyeccion_df,
        "panorama_mes": panorama_mes,
        "productos": productos,
    }


def main():

    resultado = calculate_forecast()

    print("\n========== FORECAST ENGINE ==========\n")

    print(
        f"Ventas acumuladas      : {resultado['ventas_acumuladas']}"
    )

    print(
        f"Proyección restante    : {resultado['proyeccion_restante']}"
    )

    print(
        f"FORECAST FIN DE MES    : {resultado['forecast']}"
    )

    print(
        f"Días operados          : {resultado['dias_operados']}"
    )

    print(
        f"Días restantes         : {resultado['dias_restantes']}"
    )

    print(
        f"Promedio diario        : {resultado['promedio']}"
    )

    print(
        "\n========== PANORAMA COMPLETO DEL MES ==========\n"
    )

    print(resultado["panorama_mes"].to_string(index=False))


if __name__ == "__main__":
    main()
