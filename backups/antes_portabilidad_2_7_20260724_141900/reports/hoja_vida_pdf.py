from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    ParagraphStyle,
    getSampleStyleSheet
)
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

TITULO = "HOJA DE VIDA TÉCNICA DEL COLABORADOR"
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
    spaceAfter=5
)

subtitulo_style = ParagraphStyle(
    "Subtitulo",
    parent=estilos_base["Heading2"],
    fontName="Helvetica",
    fontSize=9,
    alignment=TA_CENTER,
    textColor=colors.grey,
    spaceAfter=10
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
    fontSize=8,
    leading=10
)

titulo_experiencia_style = ParagraphStyle(
    "TituloExperiencia",
    parent=cabecera_style,
    fontName="Helvetica-Bold",
    fontSize=10,
    textColor=colors.HexColor("#16365C"),
    spaceBefore=8,
    spaceAfter=6
)

# ============================================================
# RUTA DE SALIDA
# ============================================================

def _ruta_salida(dni):

    proyecto = Path(__file__).resolve().parent.parent

    carpeta = proyecto / "exports"

    carpeta.mkdir(
        parents=True,
        exist_ok=True
    )

    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")

    return carpeta / (
        f"Hoja_Vida_{dni}_{fecha}.pdf"
    )

# ============================================================
# ENCABEZADO
# ============================================================

def _encabezado():

    elementos = []

    elementos.append(
        Paragraph(
            TITULO,
            titulo_style
        )
    )

    elementos.append(
        Paragraph(
            SUBTITULO,
            subtitulo_style
        )
    )

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    tabla = Table(

        [[

            Paragraph("<b>Fecha de emisión:</b>", cabecera_style),

            Paragraph(
                fecha,
                texto_style
            )

        ]],

        colWidths=[
            4 * cm,
            5 * cm
        ]

    )

    tabla.setStyle(

        TableStyle([

            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0)

        ])

    )

    elementos.append(tabla)

    elementos.append(
        Spacer(
            1,
            0.4 * cm
        )
    )

    return elementos


# ============================================================
# RESUMEN DEL COLABORADOR
# ============================================================

def _resumen_colaborador(datos, resumen):

    elementos = []

    nombre = (
        f"{datos[0][1]} "
        f"{datos[0][2]} "
        f"{datos[0][3]}"
    )

    tabla = Table(

        [

            [
                Paragraph("<b>DNI</b>", cabecera_style),
                Paragraph(datos[0][0], texto_style),

                Paragraph("<b>Colaborador</b>", cabecera_style),
                Paragraph(nombre, texto_style)

            ],

            [

                Paragraph("<b>Clientes</b>", cabecera_style),
                Paragraph(str(resumen[2]), texto_style),

                Paragraph("<b>Proyectos</b>", cabecera_style),
                Paragraph(str(resumen[1]), texto_style)

            ],

            [

                Paragraph("<b>Experiencias</b>", cabecera_style),
                Paragraph(str(resumen[0]), texto_style),

                Paragraph("<b>Días trabajados</b>", cabecera_style),
                Paragraph(str(resumen[3]), texto_style)

            ],

            [

                Paragraph("<b>Promedio desempeño</b>", cabecera_style),
                Paragraph(
                    f"{float(resumen[4]):.1f}",
                    texto_style
                ),

                Paragraph("<b>Último proyecto</b>", cabecera_style),
                Paragraph(datos[0][4], texto_style)
            ]

        ],

        colWidths=[
            4*cm,
            5*cm,
            4*cm,
            6*cm
        ]

    )

    tabla.setStyle(

        TableStyle([

            ("GRID",(0,0),(-1,-1),0.25,colors.grey),

            ("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#F8F9FA")),

            ("BOTTOMPADDING",(0,0),(-1,-1),6),

            ("TOPPADDING",(0,0),(-1,-1),6),

            ("LEFTPADDING",(0,0),(-1,-1),6),

            ("RIGHTPADDING",(0,0),(-1,-1),6)

        ])

    )

    elementos.append(tabla)

    elementos.append(

        Spacer(
            1,
            0.5 * cm
        )

    )

    return elementos


# ============================================================
# HISTORIAL LABORAL
# ============================================================

def _historial_laboral(datos):

    elementos = []
    elementos.append(
        Paragraph(
            "<b>HISTORIAL LABORAL</b>",
            cabecera_style
        )
    )

    elementos.append(
        Spacer(
            1,
            0.3 * cm
        )

    )

    tabla = [[

        "CLIENTE",

        "PROYECTO",

        "CARGO",

        "INICIO",

        "FIN",

        "DÍAS",

        "NOTA"

    ]]

    for fila in datos:

        tabla.append([

            Paragraph(str(fila[12]), texto_style),

            Paragraph(str(fila[4]), texto_style),

            Paragraph(str(fila[5]), texto_style),

            Paragraph(str(fila[6]), texto_style),

            Paragraph(str(fila[7]), texto_style),

            Paragraph(str(fila[8]), texto_style),

            Paragraph(
                f"{float(fila[11]):.1f}",
                texto_style
            )

        ])

    tabla_pdf = Table(

        tabla,

        repeatRows=1,

        colWidths=[

            3.2 * cm,

            3.6 * cm,

            3.0 * cm,

            2.2 * cm,

            2.2 * cm,

            1.2 * cm,

            1.2 * cm

        ]

    )

    tabla_pdf.setStyle(

        TableStyle([

            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#16365C")),

            ("TEXTCOLOR",(0,0),(-1,0),colors.white),

            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),

            ("ALIGN", (0,0), (-1,0), "CENTER"),
            ("ALIGN", (0,1), (2,-1), "LEFT"),
            ("ALIGN", (3,1), (-1,-1), "CENTER"),

            ("GRID",(0,0),(-1,-1),0.25,colors.grey),

            ("ROWBACKGROUNDS",(0,1),(-1,-1),[

                colors.white,

                colors.HexColor("#F4F6F8")

            ]),

            ("BOTTOMPADDING",(0,0),(-1,-1),5),

            ("TOPPADDING",(0,0),(-1,-1),5)

        ])

    )

    elementos.append(

        tabla_pdf

    )

    return elementos


# ============================================================
# DETALLE DE EXPERIENCIAS
# ============================================================

def _detalle_experiencias(datos):

    elementos = []

    elementos.append(
        Paragraph(
            "<b>DETALLE DE EXPERIENCIAS</b>",
            cabecera_style
        )
    )

    elementos.append(
        Spacer(
            1,
            0.35 * cm
        )
    )

    for numero, fila in enumerate(datos, start=1):

        elementos.append(
            Paragraph(
                f"EXPERIENCIA N.° {numero}",
                titulo_experiencia_style
            )
        )
        
        elementos.append(
            Spacer(

                1,

                0.15 * cm

            )

        )

        estado = (

            "Finalizado"

            if fila[7] not in (None, "", "NULL")

            else "En ejecución"

        )

        tabla = [

            [
                Paragraph("<b>Cliente</b>", cabecera_style),
                Paragraph(str(fila[12]), texto_style),
                Paragraph("<b>Unidad minera</b>", cabecera_style),
                Paragraph(str(fila[13]), texto_style)
            ],

            [
                Paragraph("<b>Contrato</b>", cabecera_style),
                Paragraph(
                    f"{fila[14]} - {fila[15]}",
                    texto_style
                ),
                Paragraph("<b>Proyecto</b>", cabecera_style),
                Paragraph(
                    f"{fila[16]} - {fila[4]}",
                    texto_style
                )
            ],

            [
                Paragraph("<b>Especialidad</b>", cabecera_style),
                Paragraph(str(fila[17]), texto_style),
                Paragraph("<b>Cargo</b>", cabecera_style),
                Paragraph(str(fila[5]), texto_style)
            ],

            [
                Paragraph("<b>Supervisor</b>", cabecera_style),
                Paragraph(str(fila[10]), texto_style),
                Paragraph("<b>Turno</b>", cabecera_style),
                Paragraph(str(fila[9]), texto_style)
            ],

            [
                Paragraph("<b>Fecha Inicio</b>", cabecera_style),
                Paragraph(str(fila[6]), texto_style),
                Paragraph("<b>Fecha Fin</b>", cabecera_style),
                Paragraph(str(fila[7]), texto_style)
            ],

            [
                Paragraph("<b>Días Trabajados</b>", cabecera_style),
                Paragraph(str(fila[8]), texto_style),
                Paragraph("<b>Desempeño</b>", cabecera_style),
                Paragraph(
                    f"{float(fila[11]):.1f}",
                    texto_style
                )
            ],

            [
                Paragraph("<b>Estado</b>", cabecera_style),
                Paragraph(estado, texto_style),
                "",
                ""
            ],

            [
                Paragraph("<b>Observaciones</b>", cabecera_style),
                Paragraph(
                    fila[18] if fila[18] else "Sin observaciones",
                    texto_style
                ),
                "",
                ""
            ]

        ]
        detalle = Table(

            tabla,

            colWidths=[

                3.5 * cm,
                5.0 * cm,
                3.5 * cm,
                5.0 * cm
            ]
        )

        detalle.setStyle(
            TableStyle([

                ("BOX", (0,0), (-1,-1), 0.6, colors.HexColor("#16365C")),
                ("SPAN", (1,6), (3,6)),
                ("SPAN", (1,7), (3,7)),
                ("GRID", (0,0), (-1,-1), 0.25, colors.grey),

                ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                ("VALIGN", (1,7), (3,7), "TOP"),

                ("ALIGN", (0,0), (0,-1), "LEFT"),
                ("ALIGN", (2,0), (2,-1), "LEFT"),
                ("ALIGN", (1,7), (3,7), "LEFT"),

                ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#E8ECEF")),
                ("BACKGROUND", (2,0), (2,-1), colors.HexColor("#E8ECEF")),

                ("BOTTOMPADDING", (0,0), (-1,-1), 6),
                ("TOPPADDING", (0,0), (-1,-1), 6),
                ("LEFTPADDING", (0,0), (-1,-1), 6),
                ("RIGHTPADDING", (0,0), (-1,-1), 6)
            ])
        )

        elementos.append(
            detalle
        )

        elementos.append(
            Spacer(
                1,
                0.60 * cm
            )
        )

    return elementos


# ============================================================
# PIE DE PÁGINA
# ============================================================

def _pie_pagina(canvas, doc):

    canvas.saveState()

    canvas.setStrokeColor(
        colors.HexColor("#C9C9C9")
    )

    canvas.line(
        2 * cm,
        1.8 * cm,
        A4[0] - 2 * cm,
        1.8 * cm
    )

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.drawString(
        2 * cm,
        1.2 * cm,
        "Sistema Histórico de Personal - MAININ"
    )

    fecha = datetime.now().strftime(
        "%d/%m/%Y %H:%M"
    )

    canvas.drawCentredString(
        A4[0] / 2,
        1.2 * cm,
        fecha
    )

    canvas.drawRightString(
        A4[0] - 2 * cm,
        1.2 * cm,
        f"Página {doc.page}"
    )

    canvas.restoreState()


# ============================================================
# GENERAR HOJA DE VIDA
# ============================================================

def generar_hoja_vida_pdf(dni):

    modelo = Participacion()

    historial = modelo.historial(dni)

    if not historial:

        raise ValueError(
            "No existe historial para el DNI indicado."
        )

    resumen = modelo.resumen_colaborador(dni)

    ruta = _ruta_salida(dni)

    documento = SimpleDocTemplate(
        str(ruta),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm
    )

    elementos = []

    # ----------------------------------------------------------
    # ENCABEZADO
    # ----------------------------------------------------------

    elementos.extend(

        _encabezado()

    )

    # ----------------------------------------------------------
    # RESUMEN DEL COLABORADOR
    # ----------------------------------------------------------

    elementos.extend(

        _resumen_colaborador(

            historial,

            resumen

        )

    )

    # ----------------------------------------------------------
    # HISTORIAL LABORAL
    # ----------------------------------------------------------

    elementos.extend(

        _historial_laboral(

            historial

        )

    )

    # ----------------------------------------------------------
    # DETALLE DE EXPERIENCIAS
    # ----------------------------------------------------------

    elementos.extend(

        _detalle_experiencias(

            historial

    )

    )

    # ----------------------------------------------------------
    # GENERAR DOCUMENTO
    # ----------------------------------------------------------

    documento.build(

        elementos,
        
        onFirstPage=_pie_pagina,

        onLaterPages=_pie_pagina

    )

    return ruta