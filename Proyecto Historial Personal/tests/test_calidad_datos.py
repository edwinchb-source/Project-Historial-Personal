import unittest

from models.calidad_datos import CalidadDatos
from controllers.calidad_datos import ControllerCalidadDatos


class CalidadDatosTests(unittest.TestCase):
    def test_analisis_no_vacio(self):
        resultado = CalidadDatos().analizar()
        self.assertIn("resumen", resultado)
        self.assertIn("observaciones", resultado)
        self.assertIn("conteos", resultado)

    def test_resumen_con_campos_principales(self):
        resumen = CalidadDatos().analizar()["resumen"]
        for campo in (
            "calidad_general",
            "registros_analizados",
            "criticos",
            "advertencias",
            "informativos",
        ):
            self.assertIn(campo, resumen)

    def test_calidad_en_rango(self):
        calidad = CalidadDatos().analizar()["resumen"]["calidad_general"]
        self.assertGreaterEqual(calidad, 0)
        self.assertLessEqual(calidad, 100)

    def test_filtro_controlador(self):
        controlador = ControllerCalidadDatos()
        controlador.analizar()
        resultado = controlador.filtrar(severidad="CRÍTICO")
        self.assertTrue(all(item["severidad"] == "CRÍTICO" for item in resultado))


if __name__ == "__main__":
    unittest.main()
