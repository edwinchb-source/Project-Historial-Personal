from __future__ import annotations

import unittest

from services.api_version import api_version_admite_escritura


class CorreccionActivacionEscritura371Tests(unittest.TestCase):
    def test_acepta_alpha9(self):
        self.assertTrue(api_version_admite_escritura("3.0-alpha9"))

    def test_acepta_alpha10_y_posteriores(self):
        self.assertTrue(api_version_admite_escritura("3.0-alpha10"))
        self.assertTrue(api_version_admite_escritura("3.0-alpha11"))

    def test_rechaza_versiones_anteriores_o_invalidas(self):
        self.assertFalse(api_version_admite_escritura("3.0-alpha8"))
        self.assertFalse(api_version_admite_escritura("3.0"))
        self.assertFalse(api_version_admite_escritura(""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
