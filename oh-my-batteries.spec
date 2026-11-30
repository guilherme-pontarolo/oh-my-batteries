# PyInstaller spec — one-folder, windowed build: dist/OhMyBatteries/OhMyBatteries.exe
a = Analysis(
    ["run.pyw"],
    datas=[("oh_my_batteries/default_config.toml", "oh_my_batteries"),
           ("oh_my_batteries/sounds/*.wav", "oh_my_batteries/sounds")],
    hiddenimports=["pystray._win32"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="OhMyBatteries",
          console=False, icon="assets/icon.ico")
coll = COLLECT(exe, a.binaries, a.datas, name="OhMyBatteries")
