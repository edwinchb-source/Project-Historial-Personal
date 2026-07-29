from models.indicador import Indicador

class Dashboard:
    def __init__(self):
        self.ind=Indicador()

    def resumen_general(self):
        return {
            "colaboradores": self.ind.total_colaboradores(),
            "clientes": self.ind.total_clientes(),
            "unidades": self.ind.total_unidades(),
            "contratos": self.ind.total_contratos(),
            "especialidades": self.ind.total_especialidades(),
            "cargos": self.ind.total_cargos(),
            "proyectos": self.ind.total_proyectos(),
            "experiencias": self.ind.total_experiencias(),
            "promedio_desempeno": self.ind.promedio_desempeno(),
        }

    def top_colaboradores(self):
        return self.ind.top_colaboradores()

    def top_clientes(self):
        return self.ind.clientes_con_mas_colaboradores()

    def top_especialidades(self):
        return self.ind.especialidades_con_mas_experiencia()
