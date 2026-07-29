from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle
)

from models.participacion import Participacion


# ============================================================
# CONFIGURACIÓN GENERAL
# ============================================================

TITULO = "SISTEMA HISTÓRICO DE PERSONAL"
SUBTITULO = "MAININ S.R.L."


# ============================================================
# ESTILOS
# ============================================================

estilos_base = getSampleStyleSheet()

titulo_style = ParagraphStyle(
    "Titulo",
    parent=estilos_base["Heading1"],
    fontName="Helvetica-Bold",
    fontSize=16,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#16365C"),
    spaceAfter=4
)

subtitulo_style = ParagraphStyle(
    "Subtitulo",
    parent=estilos_base["Heading2"],
    fontName="Helvetica",
    fontSize=9,
    alignment=TA_CENTER,
    textColor=colors.grey,
    spaceAfter=8
)

cabecera_style = ParagraphStyle(
    "Cabecera",
    parent=estilos_base["Normal"],
    fontName="Helvetica-Bold",
    fontSize=8,
    alignment=TA_LEFT,
    textColor=colors.black,
)

texto_style = ParagraphStyle(
    "Texto",
    parent=estilos_base["BodyText"],
    fontName="Helvetica",
    fontSize=7,
    leading=8
)


# ============================================================
# ENCABEZADO
# ============================================================

def encabezado(ahora):

    fecha = ahora.strftime("%d/%m/%Y")
    hora = ahora.strftime("%H:%M")

    datos = [

        [
            Paragraph("<b>Fecha :</b>", cabecera_style),
            Paragraph(fecha, texto_style),
            Paragraph("<b>Hora :</b>", cabecera_style),
            Paragraph(hora, texto_style)
        ]

    ]

    tabla = Table(
        datos,
        colWidths=[
            2.5 * cm,
            4 * cm,
            2 * cm,
            3 * cm
        ]
    )

    tabla.setStyle(

        TableStyle([

            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),

            ("LEFTPADDING", (0, 0), (-1, -1), 0),

            ("RIGHTPADDING", (0, 0), (-1, -1), 0)

        ])

    )

    return tabla


# ============================================================
# PIE DE PÁGINA
# ============================================================

def pie_pagina(canvas, doc):

    canvas.saveState()

    canvas.setStrokeColor(colors.HexColor("#BFBFBF"))

    canvas.line(
        2 * cm,
        1.8 * cm,
        doc.pagesize[0] - 2 * cm,
        1.8 * cm
    )

    canvas.setFont("Helvetica", 8)

    canvas.drawString(

        2 * cm,

        1.2 * cm,

        f"{TITULO} - {SUBTITULO}"

    )

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    canvas.drawCentredString(

        doc.pagesize[0] / 2,

        1.2 * cm,

        fecha

    )

    canvas.drawRightString(

        doc.pagesize[0] - 2 * cm,

        1.2 * cm,

        f"Página {doc.page}"

    )

    canvas.restoreState()


# ============================================================
# TABLA
# ============================================================

def construir_tabla(datos):

    encabezados = [

        "DNI",
        "COLABORADOR",
        "CLIENTE",
        "PROYECTO",
        "CARGO",
        "INICIO",
        "FIN",
        "DÍAS",
        "SUPERVISOR",
        "DESEMPEÑO"
    ]

    tabla = [encabezados]

    for fila in datos:

        tabla.append([

            Paragraph(
                str(fila[0]) if fila[0] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[1]) if fila[1] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[2]) if fila[2] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[3]) if fila[3] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[4]) if fila[4] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[5]) if fila[5] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[6]) if fila[6] is not None else "-",
                texto_style
            ),

            Paragraph(
                str(fila[7]) if fila[7] is not None else "-",

                texto_style

            ),

            Paragraph(
                str(fila[8]) if fila[8] is not None else "-",
                texto_style
            ),

            Paragraph(
                f"{float(fila[9]):.1f}"
                if fila[9] is not None
                else "-",
                texto_style
            )

        ])

    tabla_pdf = Table(

        tabla,

        repeatRows=1,

        colWidths=[

            2.0 * cm,     # DNI

            3.8 * cm,     # Colaborador

            3.0 * cm,     # Cliente

            4.2 * cm,     # Proyecto

            3.2 * cm,     # Cargo

            1.9 * cm,     # Inicio

            1.9 * cm,     # Fin

            1.2 * cm,     # Días

            3.3 * cm,     # Supervisor

            1.4 * cm      # Desempeño

        ]

    )

    tabla_pdf.setStyle(

        TableStyle([

                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16365C")),

                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),

                ("FONTSIZE", (0, 0), (-1, 0), 8),

                ("ALIGN", (0,0), (-1,0), "CENTER"),

                ("ALIGN", (1,1), (4,-1), "LEFT"),
                
                ("ALIGN", (8,1), (8,-1), "LEFT"),

                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),

                ("TOPPADDING", (0, 0), (-1, -1), 3),

                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),

                ("LEFTPADDING", (0, 0), (-1, -1), 3),

                ("RIGHTPADDING", (0, 0), (-1, -1), 3),

                ("BACKGROUND", (0, 1), (-1, -1), colors.white),

                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [

                colors.white,

                colors.HexColor("#F4F6F8")

            ])

        ])

    )

    return tabla_pdf

# ============================================================
# GENERACIÓN DEL PDF
# ============================================================

def generar_pdf():

    """

    Genera el reporte general del historial de personal.

    """

    modelo = Participacion()
    datos = modelo.reporte_general()

    ahora = datetime.now()

    fecha_reporte = ahora.strftime("%Y%m%d_%H%M%S")

    nombre_reporte = (

        f"Reporte_Historial_{fecha_reporte}.pdf"

    )

    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_reporte = carpeta / nombre_reporte

    documento = SimpleDocTemplate(

        str(ruta_reporte),

        pagesize=landscape(A4),
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=2.5 * cm

    )

    elementos = []

    # --------------------------------------------------------
    # TÍTULO
    # --------------------------------------------------------

    elementos.append(
        Paragraph(TITULO, titulo_style)
    )

    elementos.append(
        Paragraph(SUBTITULO, subtitulo_style)
    )

    elementos.append(
        encabezado(ahora)
    )

    elementos.append(
        Spacer(1, 0.15 * cm)
    )

    # --------------------------------------------------------
    # RESUMEN
    # --------------------------------------------------------

    fecha_generacion = ahora.strftime("%d/%m/%Y %H:%M")

    resumen = [

        [
            Paragraph("<b>Tipo de Reporte</b>", cabecera_style),
            Paragraph("Historial General de Personal", texto_style),

            Paragraph("<b>Registros</b>", cabecera_style),
            Paragraph(str(len(datos)), texto_style)
        ],

        [
            Paragraph("<b>Generado</b>", cabecera_style),
            Paragraph(fecha_generacion, texto_style),

            Paragraph("<b>Estado</b>", cabecera_style),
            Paragraph(
                "Correcto" if datos else "Sin información",
                texto_style
            )
        ]

    ]

    tabla_resumen = Table(
        resumen,
        colWidths=[
            3.5 * cm,
            7 * cm,
            2.8 * cm,
            4 * cm
        ]
    )

    tabla_resumen.setStyle(

        TableStyle([

            ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),

            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8F9FA")),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),

            ("TOPPADDING", (0, 0), (-1, -1), 4),

            ("LEFTPADDING", (0, 0), (-1, -1), 8),

            ("RIGHTPADDING", (0, 0), (-1, -1), 8)

        ])

    )

    elementos.append(tabla_resumen)

    elementos.append(
        Spacer(1, 0.20 * cm)
    )

    # --------------------------------------------------------
    # TABLA PRINCIPAL
    # --------------------------------------------------------

    if datos:

        elementos.append(
            construir_tabla(datos)
        )

    else:

        mensaje = Paragraph(

            """
            <br/><br/><br/>
            <b>No existen registros disponibles para generar el reporte.</b>
            """,

            ParagraphStyle(

                "SinDatos",

                parent=texto_style,

                alignment=TA_CENTER,

                fontSize=12,

                textColor=colors.red

            )

        )

        elementos.append(mensaje)

    # --------------------------------------------------------
    # GENERAR DOCUMENTO
    # --------------------------------------------------------

    documento.build(

        elementos,
        onFirstPage=pie_pagina,
        onLaterPages=pie_pagina
    )
    
    return ruta_reporte