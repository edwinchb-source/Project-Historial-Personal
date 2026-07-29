
"""
Reporte Excel ejecutivo del Sistema Histórico de Personal - MAININ.

Genera un libro con:
- Dashboard ejecutivo
- Historial laboral detallado
- Indicadores
- Rankings
- Base de colaboradores

El archivo se guarda en la carpeta "exports" del proyecto.
"""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from models.conexion import Conexion


# ---------------------------------------------------------------------
# IDENTIDAD VISUAL
# ---------------------------------------------------------------------

AZUL_PETROLEO = "476B7A"
AZUL_ACERO = "6F8FA3"
VERDE_SALVIA = "8FAF9A"
VERDE_CLARO = "DDEBE3"
AZUL_CLARO = "E3EDF2"
GRIS_FONDO = "F4F6F7"
GRIS_BORDE = "D6DEE2"
GRIS_TEXTO = "344054"
GRIS_SECUNDARIO = "667085"
BLANCO = "FFFFFF"
AMBAR_SUAVE = "D7B56D"
TERRACOTA = "C98276"

FUENTE = "Aptos"
BORDE_SUAVE = Border(
    left=Side(style="thin", color=GRIS_BORDE),
    right=Side(style="thin", color=GRIS_BORDE),
    top=Side(style="thin", color=GRIS_BORDE),
    bottom=Side(style="thin", color=GRIS_BORDE),
)


# ---------------------------------------------------------------------
# UTILIDADES DE DATOS
# ---------------------------------------------------------------------

def _consultar(sql, parametros=()):
    conexion = Conexion().conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute(sql, parametros)
        return cursor.fetchall()

    finally:
        conexion.close()


def _escalar(sql, parametros=(), valor_defecto=0):
    filas = _consultar(sql, parametros)

    if not filas or filas[0][0] is None:
        return valor_defecto

    return filas[0][0]


def _numero(valor, valor_defecto=0):
    try:
        return float(valor)

    except (TypeError, ValueError):
        return valor_defecto


def _ruta_salida():
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)

    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta / f"Dashboard_Historial_Personal_{fecha}.xlsx"


# ---------------------------------------------------------------------
# UTILIDADES DE FORMATO
# ---------------------------------------------------------------------

def _configurar_hoja(hoja, color_pestana=None):
    hoja.sheet_view.showGridLines = False

    if color_pestana:
        hoja.sheet_properties.tabColor = color_pestana


def _titulo_principal(hoja, titulo, subtitulo, ultima_columna):
    hoja.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=ultima_columna,
    )
    celda = hoja.cell(row=1, column=1)
    celda.value = titulo
    celda.font = Font(
        name=FUENTE,
        size=18,
        bold=True,
        color=BLANCO,
    )
    celda.fill = PatternFill("solid", fgColor=AZUL_PETROLEO)
    celda.alignment = Alignment(horizontal="left", vertical="center")
    hoja.row_dimensions[1].height = 30

    hoja.merge_cells(
        start_row=2,
        start_column=1,
        end_row=2,
        end_column=ultima_columna,
    )
    celda = hoja.cell(row=2, column=1)
    celda.value = subtitulo
    celda.font = Font(
        name=FUENTE,
        size=10,
        color=GRIS_SECUNDARIO,
        italic=True,
    )
    celda.fill = PatternFill("solid", fgColor=GRIS_FONDO)
    celda.alignment = Alignment(horizontal="left", vertical="center")
    hoja.row_dimensions[2].height = 21


def _encabezado_tabla(hoja, fila, encabezados, color=AZUL_PETROLEO):
    for columna, encabezado in enumerate(encabezados, start=1):
        celda = hoja.cell(row=fila, column=columna)
        celda.value = encabezado
        celda.font = Font(
            name=FUENTE,
            size=10,
            bold=True,
            color=BLANCO,
        )
        celda.fill = PatternFill("solid", fgColor=color)
        celda.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )
        celda.border = BORDE_SUAVE

    hoja.row_dimensions[fila].height = 28


def _ajustar_columnas(hoja, anchos):
    for columna, ancho in anchos.items():
        hoja.column_dimensions[columna].width = ancho


def _crear_tarjeta(
    hoja,
    rango,
    titulo,
    valor,
    color_fondo,
    formato_numero=None,
):
    inicio, fin = rango.split(":")
    hoja.merge_cells(rango)

    celda = hoja[inicio]
    celda.value = valor
    celda.font = Font(
        name=FUENTE,
        size=22,
        bold=True,
        color=GRIS_TEXTO,
    )
    celda.fill = PatternFill("solid", fgColor=color_fondo)
    celda.alignment = Alignment(horizontal="center", vertical="center")
    celda.border = BORDE_SUAVE

    if formato_numero:
        celda.number_format = formato_numero

    fila_titulo = celda.row - 1
    columna_inicio = celda.column
    columna_fin = hoja[fin].column

    hoja.merge_cells(
        start_row=fila_titulo,
        start_column=columna_inicio,
        end_row=fila_titulo,
        end_column=columna_fin,
    )

    titulo_celda = hoja.cell(row=fila_titulo, column=columna_inicio)
    titulo_celda.value = titulo.upper()
    titulo_celda.font = Font(
        name=FUENTE,
        size=9,
        bold=True,
        color=GRIS_SECUNDARIO,
    )
    titulo_celda.fill = PatternFill("solid", fgColor=BLANCO)
    titulo_celda.alignment = Alignment(horizontal="center", vertical="center")
    titulo_celda.border = BORDE_SUAVE


def _crear_tabla_excel(hoja, nombre, referencia):
    tabla = Table(displayName=nombre, ref=referencia)
    estilo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    tabla.tableStyleInfo = estilo
    hoja.add_table(tabla)


# ---------------------------------------------------------------------
# CONSULTAS PARA EL REPORTE
# ---------------------------------------------------------------------

def _obtener_kpis():
    return {
        "clientes": _escalar(
            "SELECT COUNT(*) FROM Cliente WHERE UPPER(estado) = 'ACTIVO'"
        ),
        "unidades": _escalar(
            "SELECT COUNT(*) FROM UnidadMinera WHERE UPPER(estado) = 'ACTIVO'"
        ),
        "contratos": _escalar(
            "SELECT COUNT(*) FROM Contrato WHERE UPPER(estado) = 'ACTIVO'"
        ),
        "proyectos": _escalar(
            """
            SELECT COUNT(*)
            FROM Proyecto
            WHERE UPPER(estado) IN ('ACTIVO', 'PLANIFICADO')
            """
        ),
        "colaboradores": _escalar(
            "SELECT COUNT(*) FROM Colaborador WHERE UPPER(estado) = 'ACTIVO'"
        ),
        "especialidades": _escalar(
            "SELECT COUNT(*) FROM Especialidad WHERE UPPER(estado) = 'ACTIVO'"
        ),
        "cargos": _escalar(
            "SELECT COUNT(*) FROM Cargo WHERE UPPER(estado) = 'ACTIVO'"
        ),
        "experiencias": _escalar(
            "SELECT COUNT(*) FROM ParticipacionProyecto"
        ),
        "dias_trabajados": _escalar(
            """
            SELECT IFNULL(SUM(diasTrabajados), 0)
            FROM ParticipacionProyecto
            """
        ),
        "promedio_desempeno": _numero(
            _escalar(
                """
                SELECT IFNULL(ROUND(AVG(CAST(desempeno AS REAL)), 2), 0)
                FROM ParticipacionProyecto
                WHERE desempeno IS NOT NULL
                """
            )
        ),
    }


def _obtener_historial():
    return _consultar(
        """
        SELECT
            c.dni,
            TRIM(
                c.nombres || ' ' ||
                c.apellidoPaterno || ' ' ||
                IFNULL(c.apellidoMaterno, '')
            ) AS colaborador,
            cli.nombre AS cliente,
            um.nombre AS unidadMinera,
            co.codigo AS codigoContrato,
            co.nombre AS contrato,
            IFNULL(pr.codigoProyecto, '') AS codigoProyecto,
            pr.nombre AS proyecto,
            e.nombre AS especialidad,
            ca.nombre AS cargo,
            pp.fechaInicio,
            pp.fechaFin,
            IFNULL(pp.diasTrabajados, 0),
            IFNULL(pp.turno, ''),
            IFNULL(pp.supervisor, ''),
            IFNULL(pp.desempeno, ''),
            IFNULL(pp.observaciones, ''),
            pp.estado
        FROM ParticipacionProyecto pp
        INNER JOIN Colaborador c
            ON pp.idColaborador = c.idColaborador
        INNER JOIN Proyecto pr
            ON pp.idProyecto = pr.idProyecto
        INNER JOIN Contrato co
            ON pr.idContrato = co.idContrato
        INNER JOIN Cliente cli
            ON co.idCliente = cli.idCliente
        INNER JOIN UnidadMinera um
            ON pr.idUnidad = um.idUnidad
        INNER JOIN Cargo ca
            ON pp.idCargo = ca.idCargo
        INNER JOIN Especialidad e
            ON ca.idEspecialidad = e.idEspecialidad
        ORDER BY
            c.apellidoPaterno,
            c.apellidoMaterno,
            pp.fechaInicio DESC
        """
    )


def _obtener_colaboradores():
    return _consultar(
        """
        SELECT
            c.idColaborador,
            c.dni,
            TRIM(
                c.nombres || ' ' ||
                c.apellidoPaterno || ' ' ||
                IFNULL(c.apellidoMaterno, '')
            ) AS colaborador,
            IFNULL(c.fechaNacimiento, ''),
            IFNULL(c.correo, ''),
            IFNULL(c.telefono, ''),
            IFNULL(c.fechaIngresoMainin, ''),
            c.estado,
            COUNT(DISTINCT pp.idProyecto) AS proyectos,
            IFNULL(SUM(pp.diasTrabajados), 0) AS diasTrabajados,
            IFNULL(
                ROUND(AVG(CAST(pp.desempeno AS REAL)), 2),
                0
            ) AS promedioDesempeno
        FROM Colaborador c
        LEFT JOIN ParticipacionProyecto pp
            ON c.idColaborador = pp.idColaborador
        GROUP BY
            c.idColaborador,
            c.dni,
            c.nombres,
            c.apellidoPaterno,
            c.apellidoMaterno,
            c.fechaNacimiento,
            c.correo,
            c.telefono,
            c.fechaIngresoMainin,
            c.estado
        ORDER BY
            c.apellidoPaterno,
            c.apellidoMaterno,
            c.nombres
        """
    )


def _obtener_top_colaboradores():
    return _consultar(
        """
        SELECT
            TRIM(
                c.nombres || ' ' ||
                c.apellidoPaterno || ' ' ||
                IFNULL(c.apellidoMaterno, '')
            ) AS colaborador,
            COUNT(pp.idParticipacion) AS experiencias,
            IFNULL(SUM(pp.diasTrabajados), 0) AS diasTrabajados,
            IFNULL(
                ROUND(AVG(CAST(pp.desempeno AS REAL)), 2),
                0
            ) AS promedio
        FROM Colaborador c
        INNER JOIN ParticipacionProyecto pp
            ON c.idColaborador = pp.idColaborador
        GROUP BY c.idColaborador
        ORDER BY
            promedio DESC,
            diasTrabajados DESC
        LIMIT 10
        """
    )


def _obtener_clientes_ranking():
    return _consultar(
        """
        SELECT
            cli.nombre,
            COUNT(DISTINCT pp.idColaborador) AS colaboradores,
            COUNT(pp.idParticipacion) AS experiencias
        FROM Cliente cli
        INNER JOIN Contrato co
            ON cli.idCliente = co.idCliente
        INNER JOIN Proyecto pr
            ON co.idContrato = pr.idContrato
        INNER JOIN ParticipacionProyecto pp
            ON pr.idProyecto = pp.idProyecto
        GROUP BY cli.idCliente
        ORDER BY colaboradores DESC, experiencias DESC
        LIMIT 10
        """
    )


def _obtener_especialidades_ranking():
    return _consultar(
        """
        SELECT
            e.nombre,
            COUNT(DISTINCT pp.idColaborador) AS colaboradores,
            COUNT(pp.idParticipacion) AS experiencias
        FROM Especialidad e
        INNER JOIN Cargo ca
            ON e.idEspecialidad = ca.idEspecialidad
        INNER JOIN ParticipacionProyecto pp
            ON ca.idCargo = pp.idCargo
        GROUP BY e.idEspecialidad
        ORDER BY experiencias DESC, colaboradores DESC
        LIMIT 10
        """
    )


def _obtener_proyectos_ranking():
    return _consultar(
        """
        SELECT
            pr.nombre,
            COUNT(DISTINCT pp.idColaborador) AS colaboradores,
            COUNT(pp.idParticipacion) AS experiencias
        FROM Proyecto pr
        INNER JOIN ParticipacionProyecto pp
            ON pr.idProyecto = pp.idProyecto
        GROUP BY pr.idProyecto
        ORDER BY colaboradores DESC, experiencias DESC
        LIMIT 10
        """
    )


def _obtener_distribucion_desempeno():
    return _consultar(
        """
        SELECT
            CASE
                WHEN CAST(desempeno AS REAL) >= 19 THEN '19 - 20'
                WHEN CAST(desempeno AS REAL) >= 17 THEN '17 - 18.99'
                WHEN CAST(desempeno AS REAL) >= 15 THEN '15 - 16.99'
                ELSE 'Menor de 15'
            END AS rango,
            COUNT(*)
        FROM ParticipacionProyecto
        WHERE desempeno IS NOT NULL
        GROUP BY rango
        ORDER BY
            CASE rango
                WHEN '19 - 20' THEN 1
                WHEN '17 - 18.99' THEN 2
                WHEN '15 - 16.99' THEN 3
                ELSE 4
            END
        """
    )


# ---------------------------------------------------------------------
# CREACIÓN DE HOJAS
# ---------------------------------------------------------------------

def _crear_dashboard(libro, kpis, rankings):
    hoja = libro.active
    hoja.title = "Dashboard Ejecutivo"
    _configurar_hoja(hoja, AZUL_PETROLEO)

    hoja.sheet_view.zoomScale = 85

    _titulo_principal(
        hoja,
        "MAININ S.R.L. | SISTEMA HISTÓRICO DE PERSONAL",
        (
            "Dashboard ejecutivo · "
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        ),
        14,
    )

    for fila in range(3, 42):
        hoja.row_dimensions[fila].height = 20

    _ajustar_columnas(
        hoja,
        {
            "A": 3,
            "B": 13,
            "C": 13,
            "D": 3,
            "E": 13,
            "F": 13,
            "G": 3,
            "H": 13,
            "I": 13,
            "J": 3,
            "K": 13,
            "L": 13,
            "M": 3,
            "N": 3,
        },
    )

    _crear_tarjeta(
        hoja, "B5:C7", "Clientes", kpis["clientes"], AZUL_CLARO
    )
    _crear_tarjeta(
        hoja, "E5:F7", "Proyectos", kpis["proyectos"], VERDE_CLARO
    )
    _crear_tarjeta(
        hoja,
        "H5:I7",
        "Colaboradores",
        kpis["colaboradores"],
        AZUL_CLARO,
    )
    _crear_tarjeta(
        hoja,
        "K5:L7",
        "Experiencias",
        kpis["experiencias"],
        VERDE_CLARO,
    )

    _crear_tarjeta(
        hoja, "B10:C12", "Contratos", kpis["contratos"], VERDE_CLARO
    )
    _crear_tarjeta(
        hoja,
        "E10:F12",
        "Especialidades",
        kpis["especialidades"],
        AZUL_CLARO,
    )
    _crear_tarjeta(
        hoja, "H10:I12", "Cargos", kpis["cargos"], VERDE_CLARO
    )
    _crear_tarjeta(
        hoja,
        "K10:L12",
        "Prom. desempeño",
        kpis["promedio_desempeno"],
        AZUL_CLARO,
        "0.00",
    )

    # Títulos de secciones
    secciones = [
        ("B15:F15", "COLABORADORES POR CLIENTE"),
        ("H15:L15", "EXPERIENCIAS POR ESPECIALIDAD"),
        ("B29:F29", "PROYECTOS CON MAYOR DOTACIÓN"),
        ("H29:L29", "DISTRIBUCIÓN DEL DESEMPEÑO"),
    ]

    for rango, texto in secciones:
        hoja.merge_cells(rango)
        celda = hoja[rango.split(":")[0]]
        celda.value = texto
        celda.font = Font(
            name=FUENTE,
            size=10,
            bold=True,
            color=GRIS_TEXTO,
        )
        celda.fill = PatternFill("solid", fgColor=GRIS_FONDO)
        celda.alignment = Alignment(horizontal="left", vertical="center")
        celda.border = BORDE_SUAVE

    datos = libro.create_sheet("Datos Dashboard")
    _configurar_hoja(datos, GRIS_SECUNDARIO)

    # Ranking clientes
    datos.append(["CLIENTE", "COLABORADORES", "EXPERIENCIAS"])
    for fila in rankings["clientes"]:
        datos.append(list(fila))

    fila_especialidades = max(datos.max_row + 3, 15)
    datos.cell(fila_especialidades, 1, "ESPECIALIDAD")
    datos.cell(fila_especialidades, 2, "COLABORADORES")
    datos.cell(fila_especialidades, 3, "EXPERIENCIAS")
    for fila in rankings["especialidades"]:
        datos.append(list(fila))

    fila_proyectos = max(datos.max_row + 3, 29)
    datos.cell(fila_proyectos, 1, "PROYECTO")
    datos.cell(fila_proyectos, 2, "COLABORADORES")
    datos.cell(fila_proyectos, 3, "EXPERIENCIAS")
    for fila in rankings["proyectos"]:
        datos.append(list(fila))

    fila_desempeno = max(datos.max_row + 3, 43)
    datos.cell(fila_desempeno, 1, "RANGO")
    datos.cell(fila_desempeno, 2, "TOTAL")
    for fila in rankings["desempeno"]:
        datos.append(list(fila))

    # Gráfico clientes
    if rankings["clientes"]:
        grafico = BarChart()
        grafico.type = "bar"
        grafico.style = 10
        grafico.title = "Colaboradores por cliente"
        grafico.height = 7.5
        grafico.width = 12.5
        grafico.legend = None
        grafico.y_axis.title = ""
        grafico.x_axis.title = "Colaboradores"
        valores = Reference(
            datos,
            min_col=2,
            min_row=2,
            max_row=1 + len(rankings["clientes"]),
        )
        categorias = Reference(
            datos,
            min_col=1,
            min_row=2,
            max_row=1 + len(rankings["clientes"]),
        )
        grafico.add_data(valores, titles_from_data=False)
        grafico.set_categories(categorias)
        hoja.add_chart(grafico, "B16")

    # Gráfico especialidades
    if rankings["especialidades"]:
        grafico = BarChart()
        grafico.type = "bar"
        grafico.style = 11
        grafico.title = "Experiencias por especialidad"
        grafico.height = 7.5
        grafico.width = 12.5
        grafico.legend = None
        valores = Reference(
            datos,
            min_col=3,
            min_row=fila_especialidades + 1,
            max_row=fila_especialidades + len(rankings["especialidades"]),
        )
        categorias = Reference(
            datos,
            min_col=1,
            min_row=fila_especialidades + 1,
            max_row=fila_especialidades + len(rankings["especialidades"]),
        )
        grafico.add_data(valores, titles_from_data=False)
        grafico.set_categories(categorias)
        hoja.add_chart(grafico, "H16")

    # Gráfico proyectos
    if rankings["proyectos"]:
        grafico = BarChart()
        grafico.type = "col"
        grafico.style = 12
        grafico.title = "Colaboradores por proyecto"
        grafico.height = 7.5
        grafico.width = 12.5
        grafico.legend = None
        valores = Reference(
            datos,
            min_col=2,
            min_row=fila_proyectos + 1,
            max_row=fila_proyectos + len(rankings["proyectos"]),
        )
        categorias = Reference(
            datos,
            min_col=1,
            min_row=fila_proyectos + 1,
            max_row=fila_proyectos + len(rankings["proyectos"]),
        )
        grafico.add_data(valores, titles_from_data=False)
        grafico.set_categories(categorias)
        hoja.add_chart(grafico, "B30")

    # Gráfico desempeño
    if rankings["desempeno"]:
        grafico = DoughnutChart()
        grafico.title = "Distribución del desempeño"
        grafico.height = 7.5
        grafico.width = 12.5
        grafico.holeSize = 55
        valores = Reference(
            datos,
            min_col=2,
            min_row=fila_desempeno + 1,
            max_row=fila_desempeno + len(rankings["desempeno"]),
        )
        categorias = Reference(
            datos,
            min_col=1,
            min_row=fila_desempeno + 1,
            max_row=fila_desempeno + len(rankings["desempeno"]),
        )
        grafico.add_data(valores, titles_from_data=False)
        grafico.set_categories(categorias)
        hoja.add_chart(grafico, "H30")

    datos.sheet_state = "hidden"
    hoja.freeze_panes = "B5"


def _crear_historial(libro, historial):
    hoja = libro.create_sheet("Historial Laboral")
    _configurar_hoja(hoja, VERDE_SALVIA)

    encabezados = [
        "DNI",
        "COLABORADOR",
        "CLIENTE",
        "UNIDAD MINERA",
        "CÓD. CONTRATO",
        "CONTRATO",
        "CÓD. PROYECTO",
        "PROYECTO",
        "ESPECIALIDAD",
        "CARGO",
        "FECHA INICIO",
        "FECHA FIN",
        "DÍAS",
        "TURNO",
        "SUPERVISOR",
        "DESEMPEÑO",
        "OBSERVACIONES",
        "ESTADO",
    ]

    _titulo_principal(
        hoja,
        "HISTORIAL LABORAL DE COLABORADORES",
        "Detalle consolidado de experiencias registradas",
        len(encabezados),
    )
    _encabezado_tabla(hoja, 4, encabezados)

    fila = 5
    for registro in historial:
        for columna, valor in enumerate(registro, start=1):
            celda = hoja.cell(row=fila, column=columna)
            celda.value = valor
            celda.font = Font(name=FUENTE, size=9, color=GRIS_TEXTO)
            celda.alignment = Alignment(vertical="top", wrap_text=True)
            celda.border = BORDE_SUAVE

            if fila % 2 == 0:
                celda.fill = PatternFill("solid", fgColor=GRIS_FONDO)

        hoja.cell(row=fila, column=13).number_format = "0"
        hoja.cell(row=fila, column=16).number_format = "0.00"
        fila += 1

    if historial:
        _crear_tabla_excel(
            hoja,
            "TablaHistorialLaboral",
            f"A4:{get_column_letter(len(encabezados))}{fila - 1}",
        )

    hoja.auto_filter.ref = (
        f"A4:{get_column_letter(len(encabezados))}{max(fila - 1, 4)}"
    )
    hoja.freeze_panes = "A5"
    hoja.sheet_properties.pageSetUpPr.fitToPage = True
    hoja.page_setup.orientation = "landscape"
    hoja.page_setup.fitToWidth = 1
    hoja.page_setup.fitToHeight = 0

    _ajustar_columnas(
        hoja,
        {
            "A": 13,
            "B": 30,
            "C": 24,
            "D": 22,
            "E": 16,
            "F": 31,
            "G": 16,
            "H": 37,
            "I": 22,
            "J": 27,
            "K": 13,
            "L": 13,
            "M": 10,
            "N": 14,
            "O": 24,
            "P": 13,
            "Q": 45,
            "R": 13,
        },
    )


def _crear_indicadores(libro, kpis):
    hoja = libro.create_sheet("Indicadores")
    _configurar_hoja(hoja, AZUL_ACERO)

    _titulo_principal(
        hoja,
        "INDICADORES GENERALES",
        "Resumen cuantitativo del sistema",
        4,
    )

    _encabezado_tabla(
        hoja,
        4,
        ["CATEGORÍA", "INDICADOR", "VALOR", "UNIDAD"],
    )

    filas = [
        ("Estructura", "Clientes activos", kpis["clientes"], "Registros"),
        ("Estructura", "Unidades activas", kpis["unidades"], "Registros"),
        ("Estructura", "Contratos activos", kpis["contratos"], "Registros"),
        ("Operación", "Proyectos activos/planificados", kpis["proyectos"], "Registros"),
        ("Personal", "Colaboradores activos", kpis["colaboradores"], "Personas"),
        ("Personal", "Especialidades activas", kpis["especialidades"], "Registros"),
        ("Personal", "Cargos activos", kpis["cargos"], "Registros"),
        ("Experiencia", "Experiencias laborales", kpis["experiencias"], "Registros"),
        ("Experiencia", "Días acumulados", kpis["dias_trabajados"], "Días"),
        (
            "Desempeño",
            "Promedio general de desempeño",
            kpis["promedio_desempeno"],
            "Puntos",
        ),
    ]

    for indice, registro in enumerate(filas, start=5):
        for columna, valor in enumerate(registro, start=1):
            celda = hoja.cell(row=indice, column=columna)
            celda.value = valor
            celda.font = Font(name=FUENTE, size=10, color=GRIS_TEXTO)
            celda.border = BORDE_SUAVE
            celda.alignment = Alignment(vertical="center")

            if indice % 2 == 0:
                celda.fill = PatternFill("solid", fgColor=GRIS_FONDO)

    hoja["C14"].number_format = "0.00"
    hoja.freeze_panes = "A5"

    _ajustar_columnas(
        hoja,
        {
            "A": 20,
            "B": 40,
            "C": 18,
            "D": 18,
        },
    )


def _crear_rankings(libro, rankings):
    hoja = libro.create_sheet("Rankings")
    _configurar_hoja(hoja, AMBAR_SUAVE)

    _titulo_principal(
        hoja,
        "RANKINGS EJECUTIVOS",
        "Desempeño, experiencia y distribución operativa",
        13,
    )

    # Top colaboradores
    hoja.merge_cells("A4:D4")
    hoja["A4"] = "TOP 10 COLABORADORES"
    hoja["A4"].font = Font(name=FUENTE, bold=True, color=BLANCO)
    hoja["A4"].fill = PatternFill("solid", fgColor=AZUL_PETROLEO)
    hoja["A4"].alignment = Alignment(horizontal="center")
    _encabezado_tabla(
        hoja,
        5,
        ["COLABORADOR", "EXPERIENCIAS", "DÍAS", "PROMEDIO"],
    )

    for fila, registro in enumerate(rankings["colaboradores"], start=6):
        for columna, valor in enumerate(registro, start=1):
            celda = hoja.cell(row=fila, column=columna)
            celda.value = valor
            celda.border = BORDE_SUAVE
            celda.font = Font(name=FUENTE, size=9, color=GRIS_TEXTO)
        hoja.cell(fila, 4).number_format = "0.00"

    # Clientes
    hoja.merge_cells("F4:H4")
    hoja["F4"] = "CLIENTES CON MAYOR DOTACIÓN"
    hoja["F4"].font = Font(name=FUENTE, bold=True, color=BLANCO)
    hoja["F4"].fill = PatternFill("solid", fgColor=VERDE_SALVIA)
    hoja["F4"].alignment = Alignment(horizontal="center")

    for columna, encabezado in enumerate(
        ["CLIENTE", "COLABORADORES", "EXPERIENCIAS"],
        start=6,
    ):
        celda = hoja.cell(row=5, column=columna)
        celda.value = encabezado
        celda.font = Font(name=FUENTE, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=VERDE_SALVIA)
        celda.border = BORDE_SUAVE
        celda.alignment = Alignment(horizontal="center")

    for fila, registro in enumerate(rankings["clientes"], start=6):
        for columna, valor in enumerate(registro, start=6):
            celda = hoja.cell(row=fila, column=columna)
            celda.value = valor
            celda.border = BORDE_SUAVE
            celda.font = Font(name=FUENTE, size=9, color=GRIS_TEXTO)

    # Especialidades
    hoja.merge_cells("J4:L4")
    hoja["J4"] = "ESPECIALIDADES MÁS DEMANDADAS"
    hoja["J4"].font = Font(name=FUENTE, bold=True, color=BLANCO)
    hoja["J4"].fill = PatternFill("solid", fgColor=AZUL_ACERO)
    hoja["J4"].alignment = Alignment(horizontal="center")

    for columna, encabezado in enumerate(
        ["ESPECIALIDAD", "COLABORADORES", "EXPERIENCIAS"],
        start=10,
    ):
        celda = hoja.cell(row=5, column=columna)
        celda.value = encabezado
        celda.font = Font(name=FUENTE, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=AZUL_ACERO)
        celda.border = BORDE_SUAVE
        celda.alignment = Alignment(horizontal="center")

    for fila, registro in enumerate(rankings["especialidades"], start=6):
        for columna, valor in enumerate(registro, start=10):
            celda = hoja.cell(row=fila, column=columna)
            celda.value = valor
            celda.border = BORDE_SUAVE
            celda.font = Font(name=FUENTE, size=9, color=GRIS_TEXTO)

    _ajustar_columnas(
        hoja,
        {
            "A": 33,
            "B": 15,
            "C": 13,
            "D": 13,
            "E": 3,
            "F": 28,
            "G": 16,
            "H": 16,
            "I": 3,
            "J": 28,
            "K": 16,
            "L": 16,
            "M": 3,
        },
    )

    hoja.freeze_panes = "A5"


def _crear_colaboradores(libro, colaboradores):
    hoja = libro.create_sheet("Colaboradores")
    _configurar_hoja(hoja, VERDE_SALVIA)

    encabezados = [
        "ID",
        "DNI",
        "COLABORADOR",
        "FECHA NACIMIENTO",
        "CORREO",
        "TELÉFONO",
        "INGRESO MAININ",
        "ESTADO",
        "PROYECTOS",
        "DÍAS TRABAJADOS",
        "PROMEDIO DESEMPEÑO",
    ]

    _titulo_principal(
        hoja,
        "BASE DE COLABORADORES",
        "Información general y resumen de experiencia",
        len(encabezados),
    )
    _encabezado_tabla(hoja, 4, encabezados, VERDE_SALVIA)

    fila = 5
    for registro in colaboradores:
        for columna, valor in enumerate(registro, start=1):
            celda = hoja.cell(row=fila, column=columna)
            celda.value = valor
            celda.font = Font(name=FUENTE, size=9, color=GRIS_TEXTO)
            celda.border = BORDE_SUAVE
            celda.alignment = Alignment(vertical="center", wrap_text=True)

            if fila % 2 == 0:
                celda.fill = PatternFill("solid", fgColor=GRIS_FONDO)

        hoja.cell(fila, 11).number_format = "0.00"
        fila += 1

    if colaboradores:
        _crear_tabla_excel(
            hoja,
            "TablaColaboradores",
            f"A4:K{fila - 1}",
        )

    hoja.freeze_panes = "A5"

    _ajustar_columnas(
        hoja,
        {
            "A": 8,
            "B": 13,
            "C": 33,
            "D": 17,
            "E": 30,
            "F": 16,
            "G": 17,
            "H": 13,
            "I": 12,
            "J": 17,
            "K": 20,
        },
    )


# ---------------------------------------------------------------------
# FUNCIÓN PÚBLICA
# ---------------------------------------------------------------------

def generar_excel():
    """
    Genera el Dashboard Ejecutivo y las hojas de soporte.

    Retorna:
        pathlib.Path: ruta completa del archivo creado.
    """

    kpis = _obtener_kpis()
    historial = _obtener_historial()
    colaboradores = _obtener_colaboradores()

    rankings = {
        "colaboradores": _obtener_top_colaboradores(),
        "clientes": _obtener_clientes_ranking(),
        "especialidades": _obtener_especialidades_ranking(),
        "proyectos": _obtener_proyectos_ranking(),
        "desempeno": _obtener_distribucion_desempeno(),
    }

    libro = Workbook()

    _crear_dashboard(libro, kpis, rankings)
    _crear_historial(libro, historial)
    _crear_indicadores(libro, kpis)
    _crear_rankings(libro, rankings)
    _crear_colaboradores(libro, colaboradores)

    # Propiedades del documento
    libro.properties.title = "Dashboard Histórico de Personal - MAININ"
    libro.properties.subject = "Indicadores e historial laboral"
    libro.properties.creator = "MAININ S.R.L."
    libro.properties.description = (
        "Reporte ejecutivo del Sistema Histórico de Personal."
    )
    libro.calculation.fullCalcOnLoad = True
    libro.calculation.forceFullCalc = True

    ruta = _ruta_salida()
    libro.save(ruta)

    return ruta
