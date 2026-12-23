"""Colours, fonts and the app-wide style sheet for the 23-Dec-2026 look.

Each tool has its own colour. Text, borders and buttons are near-black ink on that colour,
inputs and logs are cream, and the launcher sits on charcoal.
"""
INK, CREAM, DARK, BAR = "#161616", "#f6f5f1", "#1d1e20", "#111214"
RULE, MUTED, GREY = "#dcdad2", "#8b8a85", "#b9b8b3"
ACCENTS = {0: "#6d9df0", 1: "#46b588", 2: "#d4ff3a", 3: "#f4973c", 4: "#ef8396", 5: "#58bbd8"}
CHAINS = "#f2c94c"
LOG_TONES = {"warn": "#9a4f00", "error": "#b0102c", "done": "#16613f"}
HEAD = '"Barlow Condensed"'
BODY = '"Inter", "Segoe UI", sans-serif'

STYLE = f"""
* {{ font-family: {BODY}; color: {INK}; font-size: 15px; }}
QLabel {{ background: transparent; }}
QLabel#small {{ font-size: 14px; }}
QLabel#label {{ font-weight: 700; }}
QLabel#h2 {{ font-family: {HEAD}; font-size: 27px; font-weight: 600; }}
QLabel#title {{ font-family: {HEAD}; font-size: 40px; font-weight: 600; }}
QLabel#brand {{ font-family: {HEAD}; font-size: 25px; font-weight: 600; color: {CREAM}; }}
QLabel#tile {{ border: 2px solid {INK}; padding: 10px 12px; font-weight: 700; }}
QLabel#tileAfter {{ background: {CREAM}; border: 2px solid {CREAM}; padding: 10px 12px; font-weight: 700; }}
QLabel#arrow {{ font-size: 26px; font-weight: 400; }}
QFrame#rule {{ background: {INK}; min-height: 2px; max-height: 2px; border: 0; }}
QFrame#segbox {{ border: 2px solid {INK}; background: transparent; }}
QFrame#stepRow {{ background: {CREAM}; }}
QFrame#guide {{ background: {INK}; }}
QFrame#guide QLabel {{ color: {CREAM}; }}
QFrame#guide QPushButton {{ border-color: {CREAM}; color: {CREAM}; }}
QFrame#guide QPushButton:hover {{ background: #2e2e2e; }}
QFrame#guide QPushButton#primary {{ background: {CREAM}; color: {INK}; }}
QFrame#guide QPushButton#link {{ border: 0; }}

QLineEdit {{ background: {CREAM}; border: 2px solid {CREAM}; padding: 0 12px; min-height: 38px;
            selection-background-color: {INK}; selection-color: {CREAM}; }}
QLineEdit:focus {{ border-color: {INK}; }}
QLineEdit:read-only {{ color: #55544f; }}
QLineEdit[drop="true"] {{ border: 2px dashed {INK}; }}
QTextEdit, QPlainTextEdit {{ background: {CREAM}; border: 0; padding: 0; font-size: 15px;
                 selection-background-color: {INK}; selection-color: {CREAM}; }}

QPushButton {{ background: transparent; border: 2px solid {INK}; border-radius: 0; padding: 0 20px;
              min-height: 38px; font-weight: 700; }}
QPushButton:hover {{ background: rgba(22, 22, 22, 0.10); }}
QPushButton:pressed {{ background: rgba(22, 22, 22, 0.20); }}
QPushButton:disabled {{ color: rgba(22, 22, 22, 0.42); border-color: rgba(22, 22, 22, 0.32); }}
QPushButton#primary {{ background: {INK}; color: {CREAM}; border-color: {INK}; }}
QPushButton#primary:hover {{ background: #383838; }}
QPushButton#primary:disabled {{ background: rgba(22, 22, 22, 0.45); color: {CREAM}; }}
QPushButton#link {{ border: 0; padding: 0 2px; min-height: 30px; text-decoration: underline; }}
QPushButton#link:hover {{ background: transparent; color: #3a3a3a; }}
QPushButton#seg {{ border: 0; min-height: 36px; padding: 0 12px; }}
QPushButton#seg:checked {{ background: {INK}; color: {CREAM}; }}
QPushButton#chip {{ border: 2px solid {INK}; min-height: 24px; padding: 0 10px; font-size: 13px; font-weight: 600; }}
QPushButton#chip:checked {{ background: {INK}; color: {CREAM}; }}
QPushButton#small {{ min-height: 30px; padding: 0 10px; font-size: 14px; }}
QPushButton#icon {{ border: 0; padding: 0; min-height: 0; background: transparent; }}
QPushButton#icon:hover {{ background: rgba(22, 22, 22, 0.12); }}
QPushButton#addstep {{ text-align: left; padding: 0 10px; font-size: 14px; min-height: 44px; }}
QPushButton#danger {{ border: 0; padding: 0 2px; min-height: 30px; text-decoration: underline; color: #8c0f25; }}
QPushButton#band {{ border-color: {CREAM}; color: {CREAM}; min-height: 32px; padding: 0 14px; font-size: 14px; }}
QPushButton#band:hover {{ background: #33343a; }}

QProgressBar {{ border: 2px solid {INK}; background: transparent; min-height: 10px; max-height: 10px; }}
QProgressBar::chunk {{ background: {INK}; }}
QListWidget {{ background: transparent; border: 0; outline: 0; }}
QListWidget::item {{ background: {CREAM}; color: {INK}; padding: 10px 12px; margin-bottom: 6px; border: 0; }}
QListWidget::item:selected {{ background: {INK}; color: {CREAM}; }}
QScrollBar:vertical {{ background: {RULE}; width: 14px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {INK}; min-height: 40px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: #3a3a3a; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QToolTip {{ background: {INK}; color: {CREAM}; border: 0; padding: 5px 8px; font-size: 13px; }}
QMessageBox {{ background: {CREAM}; }}
QMessageBox QPushButton {{ min-width: 70px; }}

#launcher QLabel {{ color: {CREAM}; }}
#launcher QLabel#grey {{ color: {GREY}; font-size: 14px; }}
#launcher QPushButton {{ border-color: {CREAM}; color: {CREAM}; }}
#launcher QPushButton:hover {{ background: #33343a; }}
#launcher QPushButton#chip:checked {{ background: {CREAM}; color: {INK}; }}
#launcher QPushButton#tab {{ border: 0; border-bottom: 3px solid transparent; padding: 0 0 4px 0; min-height: 40px;
                            font-size: 19px; font-weight: 400; color: {GREY}; }}
#launcher QPushButton#tab:checked {{ border-bottom-color: {CREAM}; color: {CREAM}; font-weight: 700; }}
#launcher QPushButton#tab:hover {{ background: transparent; color: {CREAM}; }}
#launcher QPushButton#view {{ border: 0; padding: 0; min-height: 0; }}
#launcher QPushButton#view:checked {{ background: {CREAM}; }}
#launcher QFrame#searchbox {{ border: 0; border-bottom: 3px solid {CREAM}; }}
#launcher QFrame#searchbox QLineEdit {{ background: transparent; border: 0; color: {CREAM}; font-size: 19px; padding: 0;
                                       min-height: 34px; }}
#launcher QLabel#kbd {{ font-weight: 700; font-size: 15px; }}
#launcher QLabel#empty {{ font-family: {HEAD}; font-size: 30px; font-weight: 600; }}
#launcher QFrame#cardBody QLabel {{ color: {INK}; }}
#launcher QFrame#cardBody QPushButton {{ border-color: {INK}; color: {INK}; }}
#launcher QFrame#cardBody QPushButton:hover {{ background: rgba(22, 22, 22, 0.10); }}
#launcher QPushButton#open {{ border: 0; padding: 0 2px; font-size: 17px; font-weight: 800; min-height: 34px; color: {INK}; }}
#launcher QPushButton#open:hover {{ background: transparent; text-decoration: underline; }}
#launcher QPushButton#newchain {{ border: 0; font-size: 18px; color: {CREAM}; }}
#launcher QPushButton#newchain:hover {{ background: transparent; text-decoration: underline; }}
#launcher QFrame#updateBar {{ background: {CREAM}; }}
#launcher QFrame#updateBar QLabel {{ color: {INK}; }}
#launcher QFrame#updateBar QPushButton {{ border-color: {INK}; color: {INK}; }}
#launcher QFrame#updateBar QPushButton#primary {{ background: {INK}; color: {CREAM}; }}
#launcher QFrame#updateBar QPushButton:hover {{ background: rgba(22, 22, 22, 0.10); }}
#launcher QFrame#guide QLabel {{ color: {INK}; }}
#launcher QFrame#guide {{ background: {CREAM}; }}
#launcher QFrame#guide QPushButton {{ border-color: {INK}; color: {INK}; }}
#launcher QFrame#guide QPushButton:hover {{ background: rgba(22, 22, 22, 0.10); }}
#launcher QFrame#guide QPushButton#primary {{ background: {INK}; color: {CREAM}; }}
"""
