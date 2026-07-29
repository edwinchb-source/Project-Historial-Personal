from __future__ import annotations

import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TestSslWindowsDesktop384(unittest.TestCase):
    def test_api_client_usa_truststore_y_contexto_ssl(self):
        path = ROOT / "services" / "api_client.py"
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)

        imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertIn("ssl", imports)
        self.assertIn("truststore", imports)
        self.assertIn(
            "truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)",
            source,
        )
        self.assertIn("context=self.ssl_context", source)

    def test_dependencia_truststore_esta_declarada(self):
        requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("truststore>=0.10.4,<1", requirements)

if __name__ == "__main__":
    unittest.main()
