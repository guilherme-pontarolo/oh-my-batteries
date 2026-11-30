# PyInstaller spec — one-folder, windowed build: dist/OhMyBatteries/OhMyBatteries.exe
a = Analysis(
    ["run.pyw"],
    datas=[("oh_my_batteries/default_config.toml", "oh_my_batteries"),
           ("oh_my_batteries/sounds/*.wav", "oh_my_batteries/sounds")],
    hiddenimports=["pystray._win32"],
    # Dead weight at startup (the app makes no network calls and only draws/saves PNG and ICO), plus numpy,
    # which Pillow drags in when it happens to be installed on the build machine.
    excludes=["numpy", "PIL._avif", "PIL._webp", "PIL._imagingcms", "ssl", "_ssl", "_hashlib"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="OhMyBatteries",
          console=False, icon="assets/icon.ico")
coll = COLLECT(exe, a.binaries, a.datas, name="OhMyBatteries")
