from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QFrame, QLineEdit, QMessageBox, QSplitter)
from app.obs.engine import ObsController

STYLE = """
QWidget { background:#15171b; color:#e8e9ec; font-family:Segoe UI; font-size:10pt; }
QFrame#panel { background:#202329; border:1px solid #30343c; border-radius:8px; }
QLabel#brand { color:#ff3434; font-size:20pt; font-weight:800; letter-spacing:2px; }
QLabel#muted { color:#9ba1ac; }
QPushButton { background:#303640; border:0; border-radius:5px; padding:9px 14px; }
QPushButton:hover { background:#414956; }
QPushButton#primary { background:#d92732; font-weight:700; }
QPushButton#primary:hover { background:#f03945; }
QLineEdit, QListWidget { background:#111317; border:1px solid #363b44; border-radius:5px; padding:7px; }
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("REDBOX studio")
        self.resize(1440, 850)
        self.setMinimumSize(1050, 680)
        self.obs = ObsController()
        self.setStyleSheet(STYLE)
        root = QWidget(); self.setCentralWidget(root)
        outer = QVBoxLayout(root); outer.setContentsMargins(18,16,18,16); outer.setSpacing(12)

        header = QHBoxLayout()
        brand = QLabel("REDBOX"); brand.setObjectName("brand")
        subtitle = QLabel("STUDIO  /  BROADCAST CONTROL"); subtitle.setObjectName("muted")
        header.addWidget(brand); header.addWidget(subtitle); header.addStretch()
        self.status = QLabel("● DISCONNECTED"); self.status.setStyleSheet("color:#ff5555;font-weight:700")
        header.addWidget(self.status)
        outer.addLayout(header)

        connectbar = QHBoxLayout()
        self.host = QLineEdit("127.0.0.1"); self.host.setPlaceholderText("OBS host")
        self.port = QLineEdit("4455"); self.port.setMaximumWidth(85)
        self.password = QLineEdit(); self.password.setPlaceholderText("WebSocket password"); self.password.setEchoMode(QLineEdit.Password)
        connect = QPushButton("CONNECT TO OBS"); connect.setObjectName("primary"); connect.clicked.connect(self.connect_obs)
        connectbar.addWidget(QLabel("HOST")); connectbar.addWidget(self.host)
        connectbar.addWidget(QLabel("PORT")); connectbar.addWidget(self.port)
        connectbar.addWidget(self.password); connectbar.addWidget(connect)
        outer.addLayout(connectbar)

        split = QSplitter(Qt.Horizontal)
        left = self.panel("SCENES")
        ll = left.layout(); self.scenes = QListWidget(); ll.addWidget(self.scenes)
        refresh = QPushButton("REFRESH SCENES"); refresh.clicked.connect(self.refresh_scenes); ll.addWidget(refresh)
        split.addWidget(left)

        center = self.panel("PROGRAM OUTPUT")
        cl = center.layout()
        self.preview = QLabel("OBS PROGRAM OUTPUT\n\nConnect to OBS to control your live production.")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(420,330)
        self.preview.setStyleSheet("background:#090a0d;border:1px solid #343943;border-radius:6px;color:#89919e;font-size:14pt")
        cl.addWidget(self.preview,1)
        actions = QHBoxLayout()
        self.stream_btn = QPushButton("START STREAM"); self.stream_btn.setObjectName("primary"); self.stream_btn.clicked.connect(self.toggle_stream)
        self.record_btn = QPushButton("START RECORDING"); self.record_btn.clicked.connect(self.toggle_record)
        actions.addWidget(self.stream_btn); actions.addWidget(self.record_btn); cl.addLayout(actions)
        split.addWidget(center)

        right = self.panel("PRODUCTION")
        rl = right.layout()
        self.info = QLabel("Engine: OBS Studio\nControl: WebSocket v5\nOutput: Not connected")
        self.info.setObjectName("muted"); rl.addWidget(self.info)
        rl.addStretch()
        note = QLabel("Video preview is rendered by OBS. This panel controls the OBS program output.")
        note.setWordWrap(True); note.setObjectName("muted"); rl.addWidget(note)
        split.addWidget(right)
        split.setSizes([230,760,250])
        outer.addWidget(split,1)

        footer = QLabel("REDBOX studio  •  OBS ENGINE CONTROL  •  EARLY DEVELOPMENT")
        footer.setObjectName("muted"); outer.addWidget(footer)

    def panel(self, title):
        frame=QFrame(); frame.setObjectName("panel"); layout=QVBoxLayout(frame)
        label=QLabel(title); label.setStyleSheet("color:#ff4545;font-weight:800;letter-spacing:1px")
        layout.addWidget(label); return frame

    def connect_obs(self):
        try:
            self.obs.connect(self.host.text().strip(), int(self.port.text()), self.password.text())
            self.status.setText("● CONNECTED"); self.status.setStyleSheet("color:#51d18a;font-weight:700")
            self.info.setText("Engine: OBS Studio\nControl: WebSocket v5\nOutput: Connected")
            self.refresh_scenes()
        except Exception as exc:
            QMessageBox.critical(self, "OBS connection failed", str(exc))

    def refresh_scenes(self):
        try:
            names=self.obs.get_scenes()
            self.scenes.clear(); self.scenes.addItems(names)
            self.scenes.itemDoubleClicked.connect(lambda item: self.set_scene(item.text()))
        except Exception as exc:
            QMessageBox.warning(self, "Unable to load scenes", str(exc))

    def set_scene(self, name):
        try: self.obs.set_scene(name)
        except Exception as exc: QMessageBox.warning(self, "Scene switch failed", str(exc))

    def toggle_stream(self):
        try:
            active=self.obs.stream_active()
            self.obs.stop_stream() if active else self.obs.start_stream()
            self.stream_btn.setText("STOP STREAM" if not active else "START STREAM")
        except Exception as exc: QMessageBox.warning(self, "Streaming control failed", str(exc))

    def toggle_record(self):
        try:
            active=self.obs.record_active()
            self.obs.stop_record() if active else self.obs.start_record()
            self.record_btn.setText("STOP RECORDING" if not active else "START RECORDING")
        except Exception as exc: QMessageBox.warning(self, "Recording control failed", str(exc))
