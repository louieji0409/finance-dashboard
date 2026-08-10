# PyInstaller spec — builds the "Finance CPA Agent" macOS .app.
#
# Build:  cd backend && pyinstaller --noconfirm desktop.spec
# (build_macos.sh does this after building the frontend.)

import os
from PyInstaller.utils.hooks import collect_submodules

# SPECPATH is the directory containing this spec (backend/).
BACKEND = SPECPATH
REPO = os.path.dirname(BACKEND)

datas = [
    (os.path.join(REPO, "frontend", "dist"), "frontend_dist"),
    (os.path.join(BACKEND, "app", "templates"), "app/templates"),
]

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("anthropic")
    + collect_submodules("app")
)

a = Analysis(
    ["desktop.py"],
    pathex=[BACKEND],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FinanceCPAAgent",
    debug=False,
    strip=False,
    upx=False,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="FinanceCPAAgent",
)

app = BUNDLE(
    coll,
    name="Finance CPA Agent.app",
    icon=None,
    bundle_identifier="com.finance.cpaagent",
    info_plist={
        "CFBundleName": "Finance CPA Agent",
        "CFBundleDisplayName": "Finance CPA Agent",
        "NSHighResolutionCapable": True,
    },
)
