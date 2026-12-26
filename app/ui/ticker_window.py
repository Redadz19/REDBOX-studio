from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QLineEdit, QMessageBox, QInputDialog, QFileDialog,
    QSlider, QComboBox, QSpinBox, QGroupBox
)
from app.obs.engine import ObsController
from app.ticker.server import TickerServer


STYLE = """
QWidget{background:#15171b;color:#e8e9ec;font-family:Segoe UI;font-size:10pt}
QGroupBox{border:1px solid #343943;border-radius:8px;margin-top:12px;padding:12px;font-weight:700;color:#f05a65}
QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 5px}
QLineEdit,QListWidget,QComboBox,QSpinBox{background:#101216;border:1px solid #363b44;border-radius:5px;padding:7px}
QPushButton{background:#303640;border:0;border-radius:5px;padding:9px 13px}
QPushButton:hover{background:#414956}
QPushButton#primary{background:#d92732;font-weight:800}
QLabel#brand{color:#ff454f;font-size:23pt;font-weight:900;letter-spacing:2px}
QLabel#muted{color:#9ba1ac}
QSlider::groove:horizontal{height:5px;background:#3b414b}
QSlider::handle:horizontal{background:#e43b46;width:14px;margin:-5px 0;border-radius:7px}
"""


class TickerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("REDBOX studio — News Ticker")
        self.resize(1120, 760)
        self.setMinimumSize(900, 650)
        self.obs = ObsController()
        self.server = TickerServer()
        self.server.start()
        self.logo_path = None
        self.setStyleSheet(STYLE)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        header = QHBoxLayout()
        brand = QLabel("REDBOX")
        brand.setObjectName("brand")
        subtitle = QLabel("NEWS TICKER  /  LOWER THIRD")
        subtitle.setObjectName("muted")
        header.addWidget(brand)
        header.addWidget(subtitle)
        header.addStretch()
        self.obs_status = QLabel("OBS: DISCONNECTED")
        self.obs_status.setObjectName("muted")
        header.addWidget(self.obs_status)
        layout.addLayout(header)

        conn = QGroupBox("OBS CONNECTION")
        c = QHBoxLayout(conn)
        self.host = QLineEdit("127.0.0.1")
        self.port = QLineEdit("4455")
        self.port.setMaximumWidth(80)
        self.password = QLineEdit()
        self.password.setPlaceholderText("WebSocket password")
        self.password.setEchoMode(QLineEdit.Password)
        self.connect_btn = QPushButton("CONNECT")
        self.connect_btn.clicked.connect(self.connect_obs)
        for label, widget in (("HOST", self.host), ("PORT", self.port), ("PASSWORD", self.password)):
            c.addWidget(QLabel(label))
            c.addWidget(widget)
        c.addWidget(self.connect_btn)
        layout.addWidget(conn)

        body = QHBoxLayout()
        headlines_box = QGroupBox("HEADLINE PLAYLIST")
        hl = QVBoxLayout(headlines_box)
        self.headlines = QListWidget()
        self.headlines.addItem("Welcome to REDBOX studio")
        hl.addWidget(self.headlines, 1)
        add_row = QHBoxLayout()
        add_btn = QPushButton("+ ADD")
        edit_btn = QPushButton("EDIT")
        remove_btn = QPushButton("DELETE")
        up_btn = QPushButton("MOVE UP")
        down_btn = QPushButton("MOVE DOWN")
        add_btn.clicked.connect(self.add_headline)
        edit_btn.clicked.connect(self.edit_headline)
        remove_btn.clicked.connect(self.remove_headline)
        up_btn.clicked.connect(lambda: self.move_headline(-1))
        down_btn.clicked.connect(lambda: self.move_headline(1))
        for b in (add_btn, edit_btn, remove_btn, up_btn, down_btn):
            add_row.addWidget(b)
        hl.addLayout(add_row)
        body.addWidget(headlines_box, 3)

        settings = QGroupBox("TICKER SETTINGS")
        sl = QVBoxLayout(settings)
        sl.addWidget(QLabel("Scroll direction"))
        self.direction = QComboBox()
        self.direction.addItem("Right to left (Arabic)", "rtl")
        self.direction.addItem("Left to right", "ltr")
        self.direction.currentIndexChanged.connect(self.publish_state)
        sl.addWidget(self.direction)
        sl.addWidget(QLabel("Scroll speed"))
        speed_row = QHBoxLayout()
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(40, 500)
        self.speed.setValue(120)
        self.speed.valueChanged.connect(self.on_speed_changed)
        self.speed_label = QLabel("120 px/s")
        speed_row.addWidget(self.speed, 1)
        speed_row.addWidget(self.speed_label)
        sl.addLayout(speed_row)
        sl.addWidget(QLabel("Ticker height"))
        self.height = QSpinBox()
        self.height.setRange(48, 180)
        self.height.setValue(76)
        self.height.valueChanged.connect(self.publish_state)
        sl.addWidget(self.height)

        self.logo_label = QLabel("No channel logo selected")
        self.logo_label.setObjectName("muted")
        logo_btn = QPushButton("CHOOSE CHANNEL LOGO")
        clear_logo = QPushButton("REMOVE LOGO")
        logo_btn.clicked.connect(self.choose_logo)
        clear_logo.clicked.connect(self.clear_logo)
        sl.addWidget(logo_btn)
        sl.addWidget(self.logo_label)
        sl.addWidget(clear_logo)
        sl.addStretch()
        body.addWidget(settings, 2)
        layout.addLayout(body, 1)

        preview = QGroupBox("OUTPUT / PREVIEW")
        pl = QVBoxLayout(preview)
        self.preview_text = QLabel("Your ticker overlay is running locally and ready for OBS.")
        self.preview_text.setAlignment(Qt.AlignCenter)
        self.preview_text.setMinimumHeight(90)
        self.preview_text.setStyleSheet("background:#101216;border:2px solid #e32636;border-radius:5px;font-size:17pt;font-weight:700")
        pl.addWidget(self.preview_text)
        self.url_label = QLabel("Overlay URL: " + self.server.url)
        self.url_label.setObjectName("muted")
        pl.addWidget(self.url_label)
        actions = QHBoxLayout()
        self.add_obs_btn = QPushButton("ADD TICKER TO CURRENT OBS SCENE")
        self.add_obs_btn.setObjectName("primary")
        self.add_obs_btn.clicked.connect(self.add_to_obs)
        copy_btn = QPushButton("COPY OVERLAY URL")
        copy_btn.clicked.connect(self.copy_url)
        actions.addWidget(self.add_obs_btn)
        actions.addWidget(copy_btn)
        pl.addLayout(actions)
        layout.addWidget(preview)

        self.publish_state()
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(500)
        self.refresh_timer.timeout.connect(self.update_preview)
        self.refresh_timer.start()

    def current_headlines(self):
        return [self.headlines.item(i).text() for i in range(self.headlines.count())]

    def publish_state(self, *_):
        self.server.update(
            headlines=self.current_headlines(),
            speed=self.speed.value() if hasattr(self, "speed") else 120,
            direction=self.direction.currentData() if hasattr(self, "direction") else "rtl",
            logo=self.logo_path,
            height=self.height.value() if hasattr(self, "height") else 76,
        )

    def update_preview(self):
        items = self.current_headlines()
        text = "   ◆   ".join(items) if items else "No headlines — add a headline to begin"
        self.preview_text.setText(text[:110] + ("…" if len(text) > 110 else ""))

    def on_speed_changed(self, value):
        self.speed_label.setText(f"{value} px/s")
        self.publish_state()

    def add_headline(self):
        text, ok = QInputDialog.getMultiLineText(self, "Add headline", "Headline text:")
        if ok and text.strip():
            self.headlines.addItem(text.strip())
            self.publish_state()

    def edit_headline(self):
        item = self.headlines.currentItem()
        if not item:
            return
        text, ok = QInputDialog.getMultiLineText(self, "Edit headline", "Headline text:", item.text())
        if ok and text.strip():
            item.setText(text.strip())
            self.publish_state()

    def remove_headline(self):
        row = self.headlines.currentRow()
        if row >= 0:
            self.headlines.takeItem(row)
            self.publish_state()

    def move_headline(self, offset):
        row = self.headlines.currentRow()
        target = row + offset
        if row < 0 or not 0 <= target < self.headlines.count():
            return
        item = self.headlines.takeItem(row)
        self.headlines.insertItem(target, item)
        self.headlines.setCurrentRow(target)
        self.publish_state()

    def choose_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select channel logo", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if path:
            self.logo_path = path
            self.logo_label.setText(path.rsplit("/", 1)[-1].rsplit(chr(92), 1)[-1])
            self.publish_state()

    def clear_logo(self):
        self.logo_path = None
        self.logo_label.setText("No channel logo selected")
        self.publish_state()

    def connect_obs(self):
        try:
            port = int(self.port.text().strip())
            self.obs.connect(self.host.text().strip(), port, self.password.text())
            self.obs_status.setText("OBS: CONNECTED")
            self.obs_status.setStyleSheet("color:#51d18a;font-weight:800")
        except Exception as exc:
            QMessageBox.critical(self, "OBS connection failed", str(exc))

    def add_to_obs(self):
        if not self.obs.connected:
            QMessageBox.information(self, "Connect OBS", "Connect to OBS Studio first.")
            return
        try:
            scenes = self.obs.get_scenes()
            scene, ok = QInputDialog.getItem(self, "Select scene", "Add ticker to scene:", scenes, 0, False)
            if not ok or not scene:
                return
            name, ok = QInputDialog.getText(self, "Ticker source name", "Source name:", text="REDBOX News Ticker")
            if not ok or not name.strip():
                return
            self.obs.add_input(scene, name.strip(), "browser_source", {
                "url": self.server.url, "width": 1920, "height": 1080,
                "fps": 30, "shutdown": False, "restart_when_active": False
            })
            QMessageBox.information(self, "Ticker added", f"News ticker added to scene: {scene}")
        except Exception as exc:
            QMessageBox.warning(self, "Could not add ticker", str(exc))

    def copy_url(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.server.url)
        self.url_label.setText("Overlay URL copied: " + self.server.url)

    def closeEvent(self, event):
        self.server.stop()
        self.obs.disconnect()
        super().closeEvent(event)
