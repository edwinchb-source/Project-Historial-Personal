from models.participacion import Participacion


def obtener_historial(dni):

    modelo = Participacion()

    return modelo.historial(dni)


def obtener_indicadores():

    modelo = Participacion()

    return {
        "participaciones": modelo.total_participaciones(),
        "promedio": modelo.promedio_desempeno(),
        "colaborador": modelo.colaborador_mas_participaciones(),
        "proyecto": modelo.proyecto_mas_participaciones()
    }