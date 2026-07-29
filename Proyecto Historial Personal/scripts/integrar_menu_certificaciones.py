from pathlib import Path

raiz = Path.cwd()
menu = raiz / "views" / "components" / "menu_lateral.py"
principal = raiz / "views" / "principal.py"

texto = menu.read_text(encoding="utf-8")
if '("Certificaciones", "certificaciones")' not in texto:
    ancla = '        ("Cargos", "cargos"),\n'
    if ancla not in texto:
        raise RuntimeError("No se encontró el punto de integración del menú.")
    texto = texto.replace(ancla, ancla + '        ("Certificaciones", "certificaciones"),\n', 1)
    menu.write_text(texto, encoding="utf-8")

texto = principal.read_text(encoding="utf-8")
if "from views.certificaciones import" not in texto:
    ancla = "from views.cargos import (\n\n    CargosView,\n\n)\n"
    importacion = ancla + "\nfrom views.certificaciones import (\n    CertificacionesView,\n)\n"
    if ancla not in texto:
        raise RuntimeError("No se encontró el punto de importación en principal.py.")
    texto = texto.replace(ancla, importacion, 1)
if '"certificaciones": "Certificaciones Técnicas"' not in texto:
    ancla = '        "cargos": "Cargos",\n'
    texto = texto.replace(ancla, ancla + '        "certificaciones": "Certificaciones Técnicas",\n', 1)
if 'elif nombre_vista == "certificaciones":' not in texto:
    ancla = '''        elif nombre_vista == "colaboradores":\n\n            vista = ColaboradoresView(\n                self.panel_contenido,\n            )\n'''
    bloque = '''        elif nombre_vista == "certificaciones":\n\n            vista = CertificacionesView(\n                self.panel_contenido,\n            )\n\n'''
    if ancla not in texto:
        raise RuntimeError("No se encontró el punto de navegación en principal.py.")
    texto = texto.replace(ancla, bloque + ancla, 1)
principal.write_text(texto, encoding="utf-8")
print("Integración de menú y navegación: OK")
