"""Colours and the app-wide style sheet, taken from the original FileBox look."""
BG, TEXT, DIM, BLUE = "#0e121b", "#f3f6ff", "#aab5c9", "#80bcff"
SURFACE, EDGE, INPUT, LOG_BG = "#191f2b", "#30394b", "#161c27", "#111722"
TONES = {"": "#8798b6", "busy": BLUE, "done": "#5ce0bc", "warn": "#ffbd76", "error": "#ff929e"}
FONT = '"Segoe UI", "Inter", "Noto Sans", sans-serif'
MONO = '"Consolas", "DejaVu Sans Mono", monospace'

STYLE = f"""
* {{ font-family: {FONT}; color: {TEXT}; }}
QWidget#root, QDialog {{ background: {BG}; }}
QLabel {{ background: transparent; }}
QLabel#dim {{ color: {DIM}; font-size: 13px; }}
QLabel#small {{ color: {DIM}; font-size: 12px; }}
QLabel#h1 {{ font-size: 29px; font-weight: 700; }}
QLabel#h1tool {{ font-size: 25px; font-weight: 700; }}
QLabel#h2 {{ font-size: 16px; font-weight: 700; }}
QLabel#brand {{ font-size: 17px; font-weight: 700; color: #c0cadc; }}
QLabel#label {{ font-size: 14px; font-weight: 700; }}
QLabel#tile {{ background: {LOG_BG}; border: 1px solid {EDGE}; border-radius: 10px; padding: 12px;
              font-size: 15px; font-weight: 700; }}
QLabel#tileAfter {{ background: {LOG_BG}; border: 1px solid {EDGE}; border-radius: 10px; padding: 12px;
                   font-size: 15px; font-weight: 700; color: {BLUE}; }}
QLabel#kbd {{ font-size: 11px; font-weight: 700; color: {DIM}; background: #212a39; border: 1px solid #374153;
             border-radius: 6px; padding: 2px 7px; }}
QFrame#card {{ background: {SURFACE}; border: 1px solid {EDGE}; border-radius: 14px; }}
QFrame#card:hover {{ background: #1d293c; border-color: #465b77; }}
QFrame#panel {{ background: {SURFACE}; border: 1px solid {EDGE}; border-radius: 14px; }}
QFrame#newchain {{ background: {INPUT}; border: 1px dashed #465b77; border-radius: 14px; }}
QFrame#newchain:hover {{ background: #1d293c; }}
QFrame#step {{ background: {INPUT}; border: 1px solid {EDGE}; border-radius: 10px; }}
QFrame#guide {{ background: #202c40; border: 1px solid #5ca2ff; border-radius: 14px; }}
QLineEdit {{ background: {INPUT}; border: 1px solid {EDGE}; border-radius: 10px; padding: 0 12px;
            min-height: 42px; font-size: 15px; selection-background-color: #315289; }}
QLineEdit:focus {{ border-color: {BLUE}; }}
QLineEdit[drop="true"] {{ border-color: {BLUE}; background: #1c3151; }}
QPlainTextEdit, QTextEdit {{ background: {LOG_BG}; color: #d5e2f5; border: 0; border-radius: 10px; padding: 6px 8px;
                            font-family: {MONO}; font-size: 13px; selection-background-color: #315289; }}
QPushButton {{ background: #202a3b; border: 1px solid #3a4960; border-radius: 10px; padding: 0 18px;
              min-height: 40px; font-size: 14px; font-weight: 700; }}
QPushButton:hover {{ background: #2b3b52; }}
QPushButton:disabled {{ background: #1d2533; border-color: #2a3344; color: #8593a8; }}
QPushButton#primary {{ background: #67acff; border-color: #67acff; color: #091625; }}
QPushButton#primary:hover {{ background: #8fc4ff; }}
QPushButton#link {{ background: transparent; border: 0; color: {BLUE}; padding: 0 4px; min-height: 34px; text-align: left; }}
QPushButton#link:hover {{ color: {TEXT}; }}
QPushButton#plain {{ background: transparent; border: 0; color: {DIM}; font-size: 13px; padding: 0 6px; }}
QPushButton#plain:hover {{ color: {TEXT}; }}
QPushButton#danger {{ background: transparent; border: 0; color: #ff929e; font-size: 13px; }}
QPushButton#icon {{ background: transparent; border: 0; padding: 0; min-height: 0; border-radius: 10px; }}
QPushButton#icon:hover {{ background: #26314a; }}
QPushButton#chip {{ background: {SURFACE}; border: 1px solid {EDGE}; border-radius: 8px; min-height: 34px;
                   padding: 0 12px; font-size: 13px; font-weight: 400; color: #d5e2f5; }}
QPushButton#chip:checked {{ background: #213d64; border-color: #5ca2ff; }}
QPushButton#seg {{ background: transparent; border: 0; border-radius: 7px; min-height: 38px; color: {DIM}; padding: 0 10px; }}
QPushButton#seg:checked {{ background: #30405a; color: {TEXT}; }}
QPushButton#seg:hover:!checked {{ background: #252f42; }}
QPushButton#tab {{ background: transparent; border: 0; border-bottom: 3px solid transparent; border-radius: 0;
                  min-height: 42px; padding: 0 12px; font-size: 15px; color: {DIM}; }}
QPushButton#tab:checked {{ border-bottom-color: #5ca2ff; color: {TEXT}; }}
QPushButton#addstep {{ text-align: left; padding: 4px 10px; font-size: 13px; font-weight: 600; }}
QFrame#segbox {{ background: {INPUT}; border: 1px solid {EDGE}; border-radius: 10px; }}
QFrame#line {{ background: {EDGE}; max-height: 1px; min-height: 1px; border: 0; }}
QProgressBar {{ background: #283347; border: 0; border-radius: 3px; max-height: 6px; min-height: 6px; }}
QProgressBar::chunk {{ background: {BLUE}; border-radius: 3px; }}
QListWidget {{ background: transparent; border: 0; outline: 0; }}
QListWidget::item {{ background: {INPUT}; border: 1px solid {EDGE}; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }}
QListWidget::item:selected {{ background: #202c40; border-color: #5ca2ff; }}
QScrollBar:vertical {{ background: {LOG_BG}; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #3a4960; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #647794; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QToolTip {{ background: #202c40; color: {TEXT}; border: 1px solid #5ca2ff; padding: 4px; }}
QMessageBox {{ background: {BG}; }}
"""
