APP_STYLE = """
* {
    font-family: "Nunito Sans";
    font-size: 13px;
    font-weight: 500;
    color: #E9EEFC;
}

QMainWindow {
    background: transparent;
}

QWidget {
    background: transparent;
}

QFrame#glassWindow {
    background-color: rgba(13, 17, 31, 238);
    border: 1px solid rgba(190, 211, 255, 35);
    border-radius: 27px;
}

QFrame#sidebar {
    background-color: rgba(150, 173, 220, 13);
    border: 1px solid rgba(210, 225, 255, 18);
    border-radius: 21px;
}

QLabel#logo {
    font-size: 25px;
    font-weight: 700;
}

QLabel#subtitle {
    color: rgba(185, 198, 226, 125);
    font-size: 10px;
    letter-spacing: 1px;
}

QLabel#sectionTitle {
    font-size: 26px;
    font-weight: 700;
}

QLabel#muted {
    font-size: 14px;
    font-weight: 500;
}

QPushButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 11px 12px;
    text-align: left;
    color: #AEBBD5;
    font-size: 13px;
}

QPushButton:hover {
    background-color: rgba(190, 211, 255, 16);
    border: 1px solid rgba(190, 211, 255, 20);
    color: #FFFFFF;
}

QPushButton#activeNav {
    background-color: rgba(117, 153, 255, 24);
    border: 1px solid rgba(147, 177, 255, 45);
    color: #DCE7FF;
    font-weight: 600;
}

QPushButton#windowButton {
    background-color: rgba(190, 211, 255, 12);
    border: 1px solid rgba(190, 211, 255, 20);
    border-radius: 10px;
    padding: 5px;
    font-size: 14px;
    text-align: center;
}

QPushButton#windowButton:hover {
    background-color: rgba(190, 211, 255, 25);
}

QPushButton#closeButton {
    background-color: rgba(190, 211, 255, 12);
    border: 1px solid rgba(190, 211, 255, 20);
    border-radius: 10px;
    padding: 5px;
    font-size: 14px;
    text-align: center;
}

QPushButton#closeButton:hover {
    background-color: rgba(255, 90, 110, 150);
    border: 1px solid rgba(255, 130, 145, 100);
}

QFrame#inputContainer {
    background-color: rgba(160, 183, 230, 15);
    border: 1px solid rgba(205, 221, 255, 42);
    border-radius: 20px;
}

QLineEdit {
    font-family: "Nunito Sans";
    font-size: 14px;
    font-weight: 600;
}

QLineEdit::placeholder {
    color: rgba(177, 190, 218, 125);
}

QPushButton#sendButton {
    background-color: rgba(112, 151, 255, 205);
    border: 1px solid rgba(205, 221, 255, 75);
    color: white;
    border-radius: 14px;
    font-weight: 600;
    padding: 10px 19px;
}

QPushButton#sendButton:hover {
    background-color: rgba(139, 171, 255, 240);
}

QFrame#userBubble {
    background-color: rgba(93, 132, 235, 42);
    border: 1px solid rgba(143, 171, 255, 55);
    border-radius: 17px;
}

QFrame#assistantBubble {
    background-color: rgba(180, 198, 235, 13);
    border: 1px solid rgba(210, 225, 255, 24);
    border-radius: 17px;
}

QScrollArea {
    background: transparent;
    border: none;
}

QScrollArea QWidget#qt_scrollarea_viewport {
    background: transparent;
    border: none;
}

QScrollBar:vertical {
    background: transparent;
    width: 5px;
    margin: 4px 1px;
}

QScrollBar::handle:vertical {
    background: rgba(190, 211, 255, 65);
    border-radius: 2px;
    min-height: 25px;
}

QScrollBar::handle:vertical:hover {
    background: rgba(190, 211, 255, 110);
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: transparent;
}
"""
