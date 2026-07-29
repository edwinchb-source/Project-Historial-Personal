import unittest
from unittest.mock import patch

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
        # Lo que se verifica aquí es el filtrado, no el origen de los datos.
        # Sin fijar el modo, el resultado dependía de cómo estuviera
        # configurada la máquina que corre las pruebas: en modo central el
        # controlador exige una sesión viva contra la API y la prueba fallaba
        # por el entorno, no por el código.
        with patch(
            "controllers.calidad_datos.ConnectionConfigService.load"
        ) as cargar:
            cargar.return_value.is_central = False
            controlador = ControllerCalidadDatos()

        controlador.analizar()
        resultado = controlador.filtrar(severidad="CRÍTICO")
        self.assertTrue(all(item["severidad"] == "CRÍTICO" for item in resultado))


if __name__ == "__main__":
    unittest.main()
