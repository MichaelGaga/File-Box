# PyInstaller recipe for the installed app (a folder with FileBox.exe). Run "Build EXE.bat" rather than this.
EXCLUDES = ["tkinter", "pytest"] + [f"PySide6.{m}" for m in (
    "Qt3DAnimation", "Qt3DCore", "Qt3DExtras", "Qt3DInput", "Qt3DLogic", "Qt3DRender", "QtBluetooth", "QtCharts",
    "QtDataVisualization", "QtGraphs", "QtMultimedia", "QtMultimediaWidgets", "QtNfc", "QtSensors", "QtSerialPort",
    "QtSql", "QtTest", "QtTextToSpeech", "QtDesigner", "QtHelp", "QtLocation", "QtRemoteObjects", "QtScxml",
    "QtSpatialAudio", "QtStateMachine", "QtUiTools", "QtHttpServer", "QtQuick", "QtQuick3D", "QtQml", "QtPdf",
    "QtWebEngineCore", "QtWebEngineWidgets", "QtWebChannel", "QtNetwork", "QtOpenGL", "QtSvg")]

a = Analysis(["run.py"], datas=[("assets", "assets")], excludes=EXCLUDES)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="FileBox", icon="assets/icon.ico", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="FileBox")
