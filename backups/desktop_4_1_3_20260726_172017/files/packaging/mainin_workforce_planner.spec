# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parent

datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "templates"), "templates"),
    (str(ROOT / "database" / "dbhistorial.db"), "database"),
]
datas += collect_data_files("customtkinter")

truststore_datas, truststore_binaries, truststore_hiddenimports = collect_all(
    "truststore"
)
datas += truststore_datas

hiddenimports = collect_submodules("customtkinter")
hiddenimports += truststore_hiddenimports
hiddenimports += [
    "truststore",
    "truststore._api",
    "truststore._macos",
    "truststore._openssl",
    "truststore._windows",
    "tkinter",
    "tkinter.ttk",
    "sqlite3",
    "openpyxl",
    "reportlab",
]

version_file = (
    str(ROOT / "packaging" / "version_info.txt")
    if sys.platform.startswith("win")
    else None
)

a = Analysis(
    [str(ROOT / "app_desktop.py")],
    pathex=[str(ROOT)],
    binaries=truststore_binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "unittest"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MAININ Workforce Planner",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    version=version_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="MAININ Workforce Planner",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="MAININ Workforce Planner.app",
        bundle_identifier="pe.mainin.workforceplanner",
        info_plist={
            "CFBundleDisplayName": "MAININ Workforce Planner",
            "CFBundleName": "MAININ Workforce Planner",
            "CFBundleShortVersionString": "4.1.2",
            "CFBundleVersion": "4.1.2",
            "LSApplicationCategoryType": "public.app-category.business",
            "LSMinimumSystemVersion": "10.15",
            "NSHighResolutionCapable": True,
        },
    )
