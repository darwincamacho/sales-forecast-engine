from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.forecast import calculate_forecast


OUTPUTS_DIR = Path("outputs")


def _normalize_product_panorama(
    dataframe,
    tipo_predeterminado=None,
):

    datos = dataframe.copy()

    if "FECHA" not in datos.columns:
        return None

    if {"TIPO", "VENTAS"}.issubset(datos.columns):
        panorama = datos[["FECHA", "TIPO", "VENTAS"]]
    elif "PROYECCION" in datos.columns:
        panorama = (
            datos[["FECHA", "PROYECCION"]]
            .rename(columns={"PROYECCION": "VENTAS"})
            .assign(TIPO="PROYECTADO")
            [["FECHA", "TIPO", "VENTAS"]]
        )
    else:
        columna_ventas = next(
            (
                columna
                for columna in ["Ventas", "ventas", "VENTA"]
                if columna in datos.columns
            ),
            None,
        )

        if columna_ventas is None or tipo_predeterminado is None:
            return None

        panorama = (
            datos[["FECHA", columna_ventas]]
            .rename(columns={columna_ventas: "VENTAS"})
            .assign(TIPO=tipo_predeterminado)
            [["FECHA", "TIPO", "VENTAS"]]
        )

    panorama = panorama.copy()
    panorama["TIPO"] = (
        panorama["TIPO"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    return panorama[
        panorama["TIPO"].isin(["REAL", "PROYECTADO"])
    ]


def _get_product_panorama(producto):

    for clave in ["panorama_mes", "panorama"]:

        if clave in producto:
            panorama = _normalize_product_panorama(
                producto[clave]
            )

            if panorama is not None:
                return panorama

    partes = []

    for clave in [
        "detalle_real",
        "ventas_reales",
        "historico_mes",
        "detalle",
    ]:

        if clave not in producto:
            continue

        detalle = _normalize_product_panorama(
            producto[clave],
            tipo_predeterminado="REAL",
        )

        if detalle is None:
            continue

        if set(detalle["TIPO"]) == {"REAL", "PROYECTADO"}:
            return detalle

        partes.append(detalle)

    if "proyeccion_diaria" in producto:
        proyeccion = _normalize_product_panorama(
            producto["proyeccion_diaria"],
            tipo_predeterminado="PROYECTADO",
        )

        if proyeccion is not None:
            partes.append(proyeccion)

    if not partes:
        return pd.DataFrame(
            columns=["FECHA", "TIPO", "VENTAS"]
        )

    return (
        pd.concat(partes, ignore_index=True)
        .drop_duplicates(
            subset=["FECHA", "TIPO"],
            keep="last",
        )
        [["FECHA", "TIPO", "VENTAS"]]
    )

def _prepare_panorama(panorama):

    dataframe = panorama.copy()
    dataframe["FECHA"] = pd.to_datetime(dataframe["FECHA"])

    return (
        dataframe.sort_values("FECHA")
        .reset_index(drop=True)
    )


def _generate_chart(
    panorama,
    titulo,
    subtitulo,
    ruta_grafico,
):

    dataframe = _prepare_panorama(panorama)
    posiciones = list(range(len(dataframe)))

    ventas_reales = dataframe[
        dataframe["TIPO"] == "REAL"
    ]

    ventas_proyectadas = dataframe[
        dataframe["TIPO"] == "PROYECTADO"
    ]

    ancho = max(12, len(dataframe) * 0.55)
    fig, ax = plt.subplots(figsize=(ancho, 6))

    if not ventas_reales.empty:

        ax.plot(
            ventas_reales.index,
            ventas_reales["VENTAS"],
            marker="o",
            linestyle="-",
            color="tab:blue",
            label="Ventas reales",
        )

    if not ventas_proyectadas.empty:

        ax.plot(
            ventas_proyectadas.index,
            ventas_proyectadas["VENTAS"],
            marker="o",
            linestyle="--",
            color="tab:orange",
            label="Ventas proyectadas",
        )

    if not ventas_reales.empty and not ventas_proyectadas.empty:

        ultimo_real = ventas_reales.iloc[-1]
        primer_proyectado = ventas_proyectadas.iloc[0]

        ax.plot(
            [
                ventas_reales.index[-1],
                ventas_proyectadas.index[0],
            ],
            [
                ultimo_real["VENTAS"],
                primer_proyectado["VENTAS"],
            ],
            color="gray",
            linestyle="--",
            linewidth=1.5,
            alpha=0.7,
        )

    for indice, fila in dataframe.iterrows():

        ax.annotate(
            f"{fila['VENTAS']:g}",
            (indice, fila["VENTAS"]),
            textcoords="offset points",
            xytext=(0, 7),
            ha="center",
            fontsize=8,
        )

    ax.set_title(f"{titulo}\n{subtitulo}")
    ax.set_xticks(posiciones)
    ax.set_xticklabels(
        dataframe["FECHA"].dt.strftime("%d/%m"),
        rotation=45,
        ha="right",
        fontsize=8,
    )

    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    ax.margins(x=0.02, y=0.15)

    fig.tight_layout(pad=1.5)

    OUTPUTS_DIR.mkdir(exist_ok=True)
    fig.savefig(ruta_grafico, dpi=150)
    plt.close(fig)

    return str(ruta_grafico)


def generate_forecast_chart(resultado):

    producto = resultado["productos"]["MIGRA PRE A POS"]
    panorama = _get_product_panorama(producto)

    return _generate_chart(
        panorama=panorama,
        titulo="PROYECCIÓN MIGRA PRE A POS - BITEL",
        subtitulo=(
            f"Cierre estimado: {producto['forecast_fin_mes']} ventas"
            " | Meta operativa: 600"
            " | Meta contractual: 900"
        ),
        ruta_grafico=(
            OUTPUTS_DIR
            / "forecast_bitel_migra_pre_a_pos.png"
        ),
    )


def generate_global_forecast_chart(resultado):

    return _generate_chart(
        panorama=resultado["panorama_mes"],
        titulo="PROYECCIÓN GLOBAL DE VENTAS BITEL",
        subtitulo=(
            f"Cierre estimado: {resultado['forecast']} ventas"
        ),
        ruta_grafico=(
            OUTPUTS_DIR
            / "forecast_bitel_global.png"
        ),
    )


def generate_forecast_txt(resultado):

    productos = resultado["productos"]
    migra_pre = productos["MIGRA PRE A POS"]
    portabilidad = productos["PORTABILIDAD"]
    migra_pos = productos["MIGRA POS A POS"]

    panorama_migra_pre = _prepare_panorama(
        _get_product_panorama(migra_pre)
    )

    panorama_global = _prepare_panorama(
        resultado["panorama_mes"]
    )

    OUTPUTS_DIR.mkdir(exist_ok=True)

    ahora = datetime.now()
    timestamp = ahora.strftime("%Y%m%d_%H%M")
    ruta_txt = (
        OUTPUTS_DIR
        / f"bitel_forecast_{timestamp}.txt"
    )

    lineas = [
        "========================================",
        "FORECAST ENGINE - BITEL",
        "========================================",
        "",
        (
            "Fecha de actualización : "
            f"{ahora.strftime('%d/%m/%Y %H:%M')}"
        ),
        "",
        "========================================",
        "1. MIGRA PRE A POS - PRODUCTO CORE",
        "========================================",
        "",
        (
            "Meta contractual        : "
            f"{migra_pre['meta_contractual']}"
        ),
        (
            "Meta operativa temporal : "
            f"{migra_pre['meta_operativa']}"
        ),
        (
            "Ventas acumuladas       : "
            f"{migra_pre['ventas_acumuladas']}"
        ),
        (
            "Proyección restante     : "
            f"{migra_pre['proyeccion_restante']}"
        ),
        (
            "FORECAST FIN DE MES     : "
            f"{migra_pre['forecast_fin_mes']}"
        ),
        (
            "Cumplimiento meta 900   : "
            f"{migra_pre['cumplimiento_contractual_pct']:.2f}%"
        ),
        (
            "Cumplimiento meta 600   : "
            f"{migra_pre['cumplimiento_operativo_pct']:.2f}%"
        ),
        (
            "Días operados           : "
            f"{migra_pre['dias_operados']}"
        ),
        (
            "Días restantes          : "
            f"{migra_pre['dias_restantes']}"
        ),
        (
            "Promedio diario         : "
            f"{migra_pre['promedio_diario']:.2f}"
        ),
        "",
        "========================================",
        "2. PORTABILIDAD",
        "========================================",
        "",
        f"Meta                    : {portabilidad['meta']}",
        (
            "Ventas acumuladas       : "
            f"{portabilidad['ventas_acumuladas']}"
        ),
        (
            "Proyección restante     : "
            f"{portabilidad['proyeccion_restante']}"
        ),
        (
            "FORECAST FIN DE MES     : "
            f"{portabilidad['forecast_fin_mes']}"
        ),
        (
            "Cumplimiento            : "
            f"{portabilidad['cumplimiento_pct']:.2f}%"
        ),
        (
            "Días operados           : "
            f"{portabilidad['dias_operados']}"
        ),
        (
            "Días restantes          : "
            f"{portabilidad['dias_restantes']}"
        ),
        (
            "Promedio diario         : "
            f"{portabilidad['promedio_diario']:.2f}"
        ),
        "",
        "========================================",
        "3. MIGRA POS A POS",
        "========================================",
        "",
        "No aporta a la meta principal.",
        "",
        (
            "Ventas acumuladas       : "
            f"{migra_pos['ventas_acumuladas']}"
        ),
        (
            "Proyección restante     : "
            f"{migra_pos['proyeccion_restante']}"
        ),
        (
            "FORECAST FIN DE MES     : "
            f"{migra_pos['forecast_fin_mes']}"
        ),
        (
            "Días operados           : "
            f"{migra_pos['dias_operados']}"
        ),
        (
            "Días restantes          : "
            f"{migra_pos['dias_restantes']}"
        ),
        (
            "Promedio diario         : "
            f"{migra_pos['promedio_diario']:.2f}"
        ),
        "",
        "========================================",
        "4. CONSOLIDADO GLOBAL",
        "========================================",
        "",
        (
            "Ventas acumuladas       : "
            f"{resultado['ventas_acumuladas']}"
        ),
        (
            "Proyección restante     : "
            f"{resultado['proyeccion_restante']}"
        ),
        (
            "FORECAST FIN DE MES     : "
            f"{resultado['forecast']}"
        ),
        (
            "Días operados           : "
            f"{resultado['dias_operados']}"
        ),
        (
            "Días restantes          : "
            f"{resultado['dias_restantes']}"
        ),
        (
            "Promedio diario         : "
            f"{resultado['promedio']}"
        ),
        "",
        "========================================",
        "PANORAMA MIGRA PRE A POS",
        "========================================",
        "",
        "FECHA | TIPO | VENTAS",
    ]

    for _, fila in panorama_migra_pre.iterrows():

        lineas.append(
            f"{fila['FECHA'].strftime('%d/%m/%Y')} | "
            f"{fila['TIPO']} | "
            f"{fila['VENTAS']:g}"
        )

    lineas.extend(
        [
            "",
            "========================================",
            "PANORAMA GLOBAL",
            "========================================",
            "",
            "FECHA | TIPO | VENTAS",
        ]
    )

    for _, fila in panorama_global.iterrows():

        lineas.append(
            f"{fila['FECHA'].strftime('%d/%m/%Y')} | "
            f"{fila['TIPO']} | "
            f"{fila['VENTAS']:g}"
        )

    ruta_txt.write_text(
        "\n".join(lineas) + "\n",
        encoding="utf-8"
    )

    return str(ruta_txt)


def _add_pdf_page_number(canvas, document):

    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawCentredString(
        A4[0] / 2,
        10 * mm,
        "Forecast Engine Bitel | "
        f"Página {document.page} | "
        f"{datetime.now().strftime('%d/%m/%Y %H:%M')}",
    )
    canvas.restoreState()


def _create_indicator_cards(indicadores, width, height):

    estilos = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle(
        "TituloTarjeta",
        parent=estilos["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=10,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#334155"),
    )
    estilo_valor = ParagraphStyle(
        "ValorTarjeta",
        parent=estilos["Normal"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0F172A"),
    )

    tarjetas = []

    for titulo, valor in indicadores:

        tarjeta = Table(
            [
                [Paragraph(titulo, estilo_titulo)],
                [Paragraph(str(valor), estilo_valor)],
            ],
            colWidths=[width / len(indicadores) - 4],
            rowHeights=[20, height - 20],
        )

        tarjeta.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, 0), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
                    ("TOPPADDING", (0, 1), (-1, 1), 6),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
                ]
            )
        )

        tarjetas.append(tarjeta)

    tabla = Table(
        [tarjetas],
        colWidths=[width / len(tarjetas)] * len(tarjetas),
        rowHeights=[height],
    )

    tabla.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    return tabla


def generate_migra_pre_pdf(resultado, output_path):

    productos = resultado.get("productos", {})

    if "MIGRA PRE A POS" not in productos:
        raise ValueError(
            "No existe el producto MIGRA PRE A POS en el resultado."
        )

    producto = productos["MIGRA PRE A POS"]
    ruta_grafico = (
        OUTPUTS_DIR
        / "forecast_bitel_migra_pre_a_pos.png"
    )

    if not ruta_grafico.exists():
        raise FileNotFoundError(
            "El grafico MIGRA PRE A POS debe generarse antes del PDF: "
            f"{ruta_grafico}"
        )

    ruta_grafico_global = (
        OUTPUTS_DIR
        / "forecast_bitel_global.png"
    )

    if not ruta_grafico_global.exists():
        raise FileNotFoundError(
            "El gráfico global debe generarse antes de crear el PDF."
        )

    panorama = _prepare_panorama(
        _get_product_panorama(producto)
    )
    panorama_global = _prepare_panorama(
        resultado["panorama_mes"]
    )

    tipos = set(panorama["TIPO"])

    if not {"REAL", "PROYECTADO"}.issubset(tipos):
        raise ValueError(
            "El panorama MIGRA PRE A POS debe incluir registros "
            "REAL y PROYECTADO."
        )

    ruta_pdf = Path(output_path)
    ruta_pdf.parent.mkdir(parents=True, exist_ok=True)

    documento = SimpleDocTemplate(
        str(ruta_pdf),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=16 * mm,
        title="Forecast de Ventas Bitel - MIGRA PRE A POS",
        author="Forecast Engine - Bitel",
    )

    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle(
        "TituloPDF",
        parent=estilos["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitulo = ParagraphStyle(
        "SubtituloPDF",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"),
    )
    interpretacion_estilo = ParagraphStyle(
        "InterpretacionPDF",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1E293B"),
        backColor=colors.HexColor("#E2E8F0"),
        borderColor=colors.HexColor("#94A3B8"),
        borderWidth=0.5,
        borderPadding=7,
        spaceBefore=5,
        spaceAfter=6,
    )
    seccion = ParagraphStyle(
        "SeccionPDF",
        parent=titulo,
        fontSize=17,
        leading=20,
        spaceAfter=8,
    )
    resumen_estilo = ParagraphStyle(
        "ResumenPDF",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
        backColor=colors.HexColor("#F1F5F9"),
        borderColor=colors.HexColor("#CBD5E1"),
        borderWidth=0.5,
        borderPadding=7,
        spaceBefore=8,
    )

    forecast_fin_mes = producto.get(
        "forecast_fin_mes",
        producto.get("forecast", 0),
    )
    ahora = datetime.now()

    if forecast_fin_mes >= 900:
        interpretacion = (
            "El forecast supera la meta contractual de 900 ventas."
        )
    elif forecast_fin_mes >= 600:
        interpretacion = (
            "El forecast supera la meta operativa temporal de 600 "
            "ventas, pero se mantiene por debajo de la meta "
            "contractual de 900."
        )
    else:
        interpretacion = (
            "El forecast se encuentra por debajo de la meta "
            "operativa temporal de 600 ventas."
        )

    historia = [
        Paragraph(
            "FORECAST DE VENTAS BITEL<br/>MIGRA PRE A POS",
            titulo,
        ),
        Paragraph(
            "Fecha de actualización: "
            f"{ahora.strftime('%d/%m/%Y %H:%M')}",
            subtitulo,
        ),
        Spacer(1, 3 * mm),
        Table(
            [[""]],
            colWidths=[documento.width],
            rowHeights=[0.6],
            style=[
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#334155")),
            ],
        ),
        Spacer(1, 3 * mm),
        _create_indicator_cards(
            [
                ("VENTAS ACUMULADAS", producto["ventas_acumuladas"]),
                ("FORECAST FIN DE MES", forecast_fin_mes),
            ],
            documento.width,
            19 * mm,
        ),
        Spacer(1, 2 * mm),
        _create_indicator_cards(
            [
                ("PROYECCIÓN RESTANTE", producto["proyeccion_restante"]),
                ("PROMEDIO DIARIO", f"{producto['promedio_diario']:.2f}"),
            ],
            documento.width,
            19 * mm,
        ),
        Spacer(1, 2 * mm),
        _create_indicator_cards(
            [
                ("META OPERATIVA", producto["meta_operativa"]),
                (
                    "CUMPLIMIENTO META 600",
                    f"{producto['cumplimiento_operativo_pct']:.2f}%",
                ),
            ],
            documento.width,
            19 * mm,
        ),
        Spacer(1, 2 * mm),
        _create_indicator_cards(
            [
                ("META CONTRACTUAL", producto["meta_contractual"]),
                (
                    "CUMPLIMIENTO META 900",
                    f"{producto['cumplimiento_contractual_pct']:.2f}%",
                ),
            ],
            documento.width,
            19 * mm,
        ),
        Spacer(1, 2 * mm),
        _create_indicator_cards(
            [
                ("DÍAS OPERADOS", producto["dias_operados"]),
                ("DÍAS RESTANTES", producto["dias_restantes"]),
            ],
            documento.width,
            19 * mm,
        ),
        Paragraph(interpretacion, interpretacion_estilo),
        PageBreak(),
        Paragraph(
            "PROYECCIÓN MENSUAL<br/>MIGRA PRE A POS",
            seccion,
        ),
    ]

    imagen = Image(str(ruta_grafico))
    escala = min(
        documento.width / imagen.imageWidth,
        (documento.height - 35 * mm) / imagen.imageHeight,
    )
    imagen.drawWidth = imagen.imageWidth * escala
    imagen.drawHeight = imagen.imageHeight * escala
    imagen.hAlign = "CENTER"
    espacio_vertical = max(
        0,
        (documento.height - 35 * mm - imagen.drawHeight) / 2,
    )
    historia.extend(
        [
            Spacer(1, espacio_vertical),
            imagen,
            PageBreak(),
        ]
    )

    historia.extend(
        [
            Paragraph(
                "PANORAMA COMPLETO DEL MES<br/>MIGRA PRE A POS",
                seccion,
            ),
        ]
    )

    datos_tabla = [["FECHA", "TIPO", "VENTAS"]]

    for _, fila in panorama.iterrows():
        datos_tabla.append(
            [
                fila["FECHA"].strftime("%d/%m/%Y"),
                fila["TIPO"],
                f"{fila['VENTAS']:.0f}",
            ]
        )

    tabla_panorama = Table(
        datos_tabla,
        colWidths=[
            documento.width * 0.34,
            documento.width * 0.33,
            documento.width * 0.33,
        ],
        rowHeights=[5 * mm] * len(datos_tabla),
        repeatRows=1,
        splitByRow=1,
        hAlign="CENTER",
    )

    estilo_tabla = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]

    for indice in range(1, len(datos_tabla)):
        if indice % 2 == 0:
            estilo_tabla.append(
                (
                    "BACKGROUND",
                    (0, indice),
                    (-1, indice),
                    colors.HexColor("#F1F5F9"),
                )
            )

    tabla_panorama.setStyle(TableStyle(estilo_tabla))

    resumen = (
        f"<b>Ventas acumuladas:</b> {producto['ventas_acumuladas']} &nbsp;&nbsp; "
        f"<b>Proyección restante:</b> {producto['proyeccion_restante']} &nbsp;&nbsp; "
        f"<b>Forecast fin de mes:</b> {forecast_fin_mes}<br/>"
        f"<b>Meta operativa:</b> {producto['meta_operativa']} &nbsp;&nbsp; "
        f"<b>Meta contractual:</b> {producto['meta_contractual']}<br/>"
        f"<b>Cumplimiento meta 600:</b> "
        f"{producto['cumplimiento_operativo_pct']:.2f}% &nbsp;&nbsp; "
        f"<b>Cumplimiento meta 900:</b> "
        f"{producto['cumplimiento_contractual_pct']:.2f}%"
    )

    imagen_global = Image(str(ruta_grafico_global))
    escala_global = min(
        documento.width / imagen_global.imageWidth,
        (documento.height - 42 * mm) / imagen_global.imageHeight,
    )
    imagen_global.drawWidth = (
        imagen_global.imageWidth * escala_global
    )
    imagen_global.drawHeight = (
        imagen_global.imageHeight * escala_global
    )
    imagen_global.hAlign = "CENTER"
    espacio_global = max(
        0,
        (
            documento.height
            - 42 * mm
            - imagen_global.drawHeight
        ) / 2,
    )

    historia.extend(
        [
            tabla_panorama,
            Paragraph(resumen, resumen_estilo),
            PageBreak(),
            Paragraph(
                "PROYECCIÓN GLOBAL DE VENTAS BITEL",
                seccion,
            ),
            Paragraph(
                f"Cierre estimado: {resultado['forecast']} ventas",
                subtitulo,
            ),
            Spacer(1, espacio_global),
            imagen_global,
            PageBreak(),
            Paragraph(
                "PANORAMA GLOBAL DE VENTAS<br/>BITEL",
                seccion,
            ),
        ]
    )

    datos_global = [["FECHA", "TIPO", "VENTAS"]]

    for _, fila in panorama_global.iterrows():
        datos_global.append(
            [
                fila["FECHA"].strftime("%d/%m/%Y"),
                fila["TIPO"],
                f"{fila['VENTAS']:.0f}",
            ]
        )

    tabla_global = Table(
        datos_global,
        colWidths=[
            documento.width * 0.34,
            documento.width * 0.33,
            documento.width * 0.33,
        ],
        rowHeights=[5 * mm] * len(datos_global),
        repeatRows=1,
        splitByRow=1,
        hAlign="CENTER",
    )

    estilo_global = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]

    for indice in range(1, len(datos_global)):
        if indice % 2 == 0:
            estilo_global.append(
                (
                    "BACKGROUND",
                    (0, indice),
                    (-1, indice),
                    colors.HexColor("#F1F5F9"),
                )
            )

    tabla_global.setStyle(TableStyle(estilo_global))

    resumen_global = (
        f"<b>Ventas acumuladas globales:</b> "
        f"{resultado['ventas_acumuladas']}<br/>"
        f"<b>Proyección restante global:</b> "
        f"{resultado['proyeccion_restante']}<br/>"
        f"<b>Forecast global:</b> {resultado['forecast']}"
    )

    historia.extend(
        [
            tabla_global,
            Paragraph(resumen_global, resumen_estilo),
        ]
    )

    documento.build(
        historia,
        onFirstPage=_add_pdf_page_number,
        onLaterPages=_add_pdf_page_number,
    )

    return str(ruta_pdf)


def generate_forecast_report():

    resultado = calculate_forecast()

    ruta_grafico = generate_forecast_chart(resultado)
    ruta_grafico_global = generate_global_forecast_chart(
        resultado
    )
    ruta_pdf = generate_migra_pre_pdf(
        resultado,
        OUTPUTS_DIR / "forecast_bitel_migra_pre_a_pos.pdf",
    )
    ruta_txt = generate_forecast_txt(resultado)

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

    print(f"\nGráfico MIGRA PRE      : {ruta_grafico}")
    print(f"PDF ejecutivo          : {ruta_pdf}")
    print(f"Gráfico global         : {ruta_grafico_global}")
    print(f"Reporte TXT generado   : {ruta_txt}")

    return {
        "resultado": resultado,
        "grafico": ruta_grafico,
        "pdf": ruta_pdf,
        "grafico_global": ruta_grafico_global,
        "txt": ruta_txt,
    }
