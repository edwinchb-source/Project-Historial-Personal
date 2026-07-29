import unittest
from pathlib import Path
import sys
from types import SimpleNamespace

sys.modules.setdefault(
    "truststore",
    SimpleNamespace(inject_into_ssl=lambda: None),
)
from services.workforce_central_gateway import WorkforceCentralGateway


ROOT = Path(__file__).resolve().parents[1]


class Desktop416R3ColumnasExperienciasTests(unittest.TestCase):

    def test_gateway_separa_dni_y_colaborador(self):
        fila = WorkforceCentralGateway._participation_list_tuple(
            {
                "id_participation": 31,
                "id_collaborator": 8,
                "id_project": 2,
                "id_position": 4,
                "dni": "41707976",
                "collaborator": "HUIZA BARTOLO FERNANDO SIMON",
                "project": "Servicio Integral",
                "position": "Soldador 3G",
                "start_date": "2026-07-02",
                "end_date": "2026-07-10",
                "days_worked": 8,
                "shift": "DIA",
                "supervisor": "SUPERVISOR",
                "observations": "",
                "performance": "18.0",
            },
            {2: "P001"},
        )

        self.assertEqual(len(fila), 15)
        self.assertEqual(fila[4], "41707976")
        self.assertEqual(fila[5], "HUIZA BARTOLO FERNANDO SIMON")
        self.assertNotIn("41707976", fila[5])

    def test_modelo_local_entrega_campos_independientes(self):
        codigo = (ROOT / "models" / "participacion.py").read_text(encoding="utf-8")
        self.assertIn("c.dni AS dni", codigo)
        self.assertNotIn("c.dni || ' - ' || TRIM", codigo)

    def test_controlador_convierte_fechas_en_nueva_posicion(self):
        codigo = (ROOT / "controllers" / "participaciones.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("datos[8] = self._fecha_desde_bd(datos[8])", codigo)
        self.assertIn("datos[9] = self._fecha_desde_bd(datos[9])", codigo)

    def test_tabla_muestra_dni_antes_de_colaborador(self):
        codigo = (ROOT / "views" / "participaciones.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"dni": "DNI"', codigo)
        self.assertLess(
            codigo.index('"dni",\n            "colaborador"'),
            codigo.index('"proyecto",'),
        )
        self.assertIn(
            "fila[0],\n                fila[4],\n                fila[5],",
            codigo,
        )


if __name__ == "__main__":
    unittest.main()
