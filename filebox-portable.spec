# PyInstaller recipe for the portable copy: one FileBox-Portable.exe that runs from anywhere, USB stick included.
# Its settings go in a "FileBox data" folder next to the exe.
EXCLUDES = ["tkinter", "pytest"] + [f"PySide6.{m}" for m in (
    "Qt3DAnimation", "Qt3DCore", "Qt3DExtras", "Qt3DInput", "Qt3DLogic", "Qt3DRender", "QtBluetooth", "QtCharts",
    "QtDataVisualization", "QtGraphs", "QtMultimedia", "QtMultimediaWidgets", "QtNfc", "QtSensors", "QtSerialPort",
    "QtSql", "QtTest", "QtTextToSpeech", "QtDesigner", "QtHelp", "QtLocation", "QtRemoteObjects", "QtScxml",
    "QtSpatialAudio", "QtStateMachine", "QtUiTools", "QtHttpServer", "QtQuick", "QtQuick3D", "QtQml", "QtPdf",
    "QtWebEngineCore", "QtWebEngineWidgets", "QtWebChannel", "QtNetwork", "QtOpenGL", "QtSvg")]


a = Analysis(["run.py"], datas=[("assets", "assets")], excludes=EXCLUDES)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="FileBox-Portable", icon="assets/icon.ico", console=False)
