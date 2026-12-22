# PyInstaller spec. Build with:  pyinstaller dashterm.spec
import sys

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []

# Textual loads widgets lazily and ships its own CSS, so bundle all of it.
packages = ["textual"]
if sys.platform == "win32":
    packages += ["pycaw", "comtypes"]  # audio

for package in packages:
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

datas += [("src/dashterm/app.tcss", "dashterm")]

a = Analysis(
    ["packaging/entry.py"],
    pathex=["src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="dashterm",
    console=True,
    upx=False,
)
