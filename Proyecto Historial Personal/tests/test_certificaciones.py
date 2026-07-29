import unittest
from models.certificacion import Certificacion


class TestCertificaciones(unittest.TestCase):
    def test_normalizar_fecha(self):
        self.assertEqual(Certificacion.normalizar_fecha("24-07-2026"), "2026-07-24")
        self.assertEqual(Certificacion.normalizar_fecha("2026-07-24"), "2026-07-24")
        self.assertIsNone(Certificacion.normalizar_fecha(""))

    def test_fecha_visible(self):
        self.assertEqual(Certificacion.fecha_visible("2026-07-24"), "24-07-2026")


if __name__ == "__main__":
    unittest.main()
