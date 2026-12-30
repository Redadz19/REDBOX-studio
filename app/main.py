import sys
from PySide6.QtWidgets import QApplication
from app.ui.ticker_window import TickerWindow
from app.ui.ticker_control import TickerControlWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("REDBOX studio")
    app.setStyle("Fusion")

    # Keep the graphics engine alive in the background. The dedicated ticker
    # control is the primary window; advanced graphics remain accessible there.
    engine_window = TickerWindow()
    engine_window.hide()
    control_window = TickerControlWindow(engine_window)
    control_window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
