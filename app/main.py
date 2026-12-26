import sys
from PySide6.QtWidgets import QApplication
from app.ui.ticker_window import TickerWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("REDBOX studio")
    app.setStyle("Fusion")
    window = TickerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
