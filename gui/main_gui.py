
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont, QFontDatabase

from gui.main_window import MainWindow


def load_fonts():
    font_dir = (
        Path(__file__).resolve().parent.parent
        / "assets"
        / "fonts"
        / "nunito_sans"
    )

    print("\n========== FONT DIAGNOSTICS ==========")
    print("Папка:", font_dir)
    print("Существует:", font_dir.exists())

    font_files = [
        "NunitoSans-Regular.ttf",
        "NunitoSans-Medium.ttf",
        "NunitoSans-SemiBold.ttf",
        "NunitoSans-Bold.ttf",
    ]

    for filename in font_files:
        font_path = font_dir / filename

        print(f"\nФайл: {filename}")
        print("Путь:", font_path)
        print("Существует:", font_path.exists())

        if not font_path.exists():
            continue

        print("Размер:", font_path.stat().st_size)

        font_id = QFontDatabase.addApplicationFont(str(font_path))

        print("Font ID:", font_id)

        if font_id != -1:
            print(
                "Семейства:",
                QFontDatabase.applicationFontFamilies(font_id)
            )

    print("======================================\n")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("kazAI")

    load_fonts()

    font = QFont("Nunito Sans", 10)
    font.setWeight(QFont.Weight.Medium)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
