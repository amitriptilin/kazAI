APP_STYLE = """
QWidget { font-family: "Nunito Sans"; color: #EAF6FF; font-size: 14px; }
QLabel { background: transparent; }
QLabel#brand { font-size: 19px; font-weight: 700; }
QLabel#hello { font-size: 30px; font-weight: 700; }
QLabel#hint { color: rgba(234, 246, 255, 165); }
QLineEdit { background: transparent; border: none; font-size: 15px; padding: 10px; }
QPushButton {
    background: rgba(235, 245, 255, 24);
    border: 1px solid rgba(235, 245, 255, 55);
    border-radius: 17px; padding: 8px 16px;
}
QPushButton:hover { background: rgba(235, 245, 255, 52); }
QPushButton:pressed { background: rgba(235, 245, 255, 80); }
QPushButton:focus { border: 1px solid #8FF3EC; }
QPushButton#round { padding: 0; min-width: 34px; max-width: 34px; min-height: 34px; max-height: 34px; }
QPushButton#send { background: #EAF6FF; color: #0A1530; font-weight: 700; padding: 10px 22px; border-radius: 18px; }
QPushButton#send:hover { background: #FFFFFF; }
QScrollArea, QWidget#chat { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 5px; }
QScrollBar::handle:vertical { background: rgba(235, 245, 255, 70); border-radius: 2px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { height: 0; background: none; }
"""

APP_STYLE += """
QLabel#cardTitle { font-size: 17px; font-weight: 700; }
QProgressBar { background: rgba(235, 245, 255, 35); border: none; border-radius: 4px; }
QProgressBar::chunk { background: #5CE6D8; border-radius: 4px; }
QProgressBar[hot="true"]::chunk { background: #FF6B85; }
"""

APP_STYLE += """
QPushButton:checked { background: rgba(235, 245, 255, 95); border: 1px solid #EAF6FF; }
"""

APP_STYLE += """
QListWidget { background: rgba(235, 245, 255, 16); border: none; border-radius: 16px; padding: 6px; }
QListWidget::item { padding: 6px; border-radius: 10px; }
QListWidget::item:selected { background: rgba(235, 245, 255, 60); color: #FFFFFF; }
"""
