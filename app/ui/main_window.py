from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFrame, QLineEdit, QMessageBox, QSplitter
)
from app.obs.engine import ObsController

STYLE = """
QWidget { background:#15171b; color:#e8e9ec; font-family:Segoe UI; font-size:10pt; }
QFrame#panel { background:#202329; border:1px solid #30343c; border-radius:8px; }
QLabel#brand { color:#ff3434; font-size:20pt; font-weight:800; letter-spacing:2px; }
QLabel#muted { color:#9ba1ac; }
QPushButton { background:#303640; border:0; border-radius:5px; padding:9px 14px; }
QPushButton:hover { background:#414956; }
QPushButton:disabled { color:#68707c; background:#252930; }
QPushButton#primary { background:#d92732; font-weight:700; }
QPushButton#primary:hover { background:#f03945; }
QLineEdit, QListWidget { background:#111317; border:1px solid #363b44; border-radius:5px; padding:7px; }
QListWidget::item:selected { background:#713039; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("REDBOX studio")
        self.resize(1440, 850)
        self.setMinimumSize(1050, 680)
        self.obs = ObsController()
        self.current_scene = None
        self.setStyleSheet(STYLE)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(12)

        header = QHBoxLayout()
        brand = QLabel("REDBOX")
        brand.setObjectName("brand")
        subtitle = QLabel("STUDIO  /  BROADCAST CONTROL")
        subtitle.setObjectName("muted")
        header.addWidget(brand)
        header.addWidget(subtitle)
        header.addStretch()
        self.status = QLabel("● DISCONNECTED")
        self.status.setStyleSheet("color:#ff5555;font-weight:700")
        header.addWidget(self.status)
        outer.addLayout(header)

        connectbar = QHBoxLayout()
        self.host = QLineEdit("127.0.0.1")
        self.host.setPlaceholderText("OBS host")
        self.port = QLineEdit("4455")
        self.port.setMaximumWidth(85)
        self.password = QLineEdit()
        self.password.setPlaceholderText("WebSocket password")
        self.password.setEchoMode(QLineEdit.Password)
        self.connect_btn = QPushButton("CONNECT TO OBS")
        self.connect_btn.setObjectName("primary")
        self.connect_btn.clicked.connect(self.connect_obs)
        connectbar.addWidget(QLabel("HOST"))
        connectbar.addWidget(self.host)
        connectbar.addWidget(QLabel("PORT"))
        connectbar.addWidget(self.port)
        connectbar.addWidget(self.password)
        connectbar.addWidget(self.connect_btn)
        outer.addLayout(connectbar)

        split = QSplitter(Qt.Horizontal)

        scenes_panel = self.panel("SCENES")
        scenes_layout = scenes_panel.layout()
        self.scenes = QListWidget()
        self.scenes.currentTextChanged.connect(self.on_scene_selected)
        scenes_layout.addWidget(self.scenes)
        refresh = QPushButton("REFRESH SCENES")
        refresh.clicked.connect(self.refresh_scenes)
        scenes_layout.addWidget(refresh)
        split.addWidget(scenes_panel)

        center = self.panel("PROGRAM OUTPUT")
        center_layout = center.layout()
        self.preview = QLabel(
            "OBS PROGRAM OUTPUT\n\nConnect to OBS to control your live production."
        )
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(420, 330)
        self.preview.setStyleSheet(
            "background:#090a0d;border:1px solid #343943;border-radius:6px;"
            "color:#89919e;font-size:14pt"
        )
        center_layout.addWidget(self.preview, 1)
        actions = QHBoxLayout()
        self.stream_btn = QPushButton("START STREAM")
        self.stream_btn.setObjectName("primary")
        self.stream_btn.clicked.connect(self.toggle_stream)
        self.record_btn = QPushButton("START RECORDING")
        self.record_btn.clicked.connect(self.toggle_record)
        actions.addWidget(self.stream_btn)
        actions.addWidget(self.record_btn)
        center_layout.addLayout(actions)
        split.addWidget(center)

        production = self.panel("SCENE ITEMS")
        production_layout = production.layout()
        self.scene_label = QLabel("No scene selected")
        self.scene_label.setObjectName("muted")
        production_layout.addWidget(self.scene_label)
        self.items = QListWidget()
        production_layout.addWidget(self.items, 1)
        self.remove_item_btn = QPushButton("REMOVE SELECTED ITEM")
        self.remove_item_btn.clicked.connect(self.remove_selected_item)
        production_layout.addWidget(self.remove_item_btn)
        self.info = QLabel("Engine: OBS Studio\nControl: WebSocket v5\nOutput: Not connected")
        self.info.setObjectName("muted")
        self.info.setWordWrap(True)
        production_layout.addWidget(self.info)
        split.addWidget(production)
        split.setSizes([230, 760, 280])
        outer.addWidget(split, 1)

        footer = QLabel("REDBOX studio  •  OBS ENGINE CONTROL  •  EARLY DEVELOPMENT")
        footer.setObjectName("muted")
        outer.addWidget(footer)

        self.set_connected_controls(False)
        self.status_timer = QTimer(self)
        self.status_timer.setInterval(2000)
        self.status_timer.timeout.connect(self.refresh_output_status)

    def panel(self, title):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        label = QLabel(title)
        label.setStyleSheet("color:#ff4545;font-weight:800;letter-spacing:1px")
        layout.addWidget(label)
        return frame

    def set_connected_controls(self, connected):
        for widget in (
            self.scenes, self.stream_btn, self.record_btn,
            self.remove_item_btn
        ):
            widget.setEnabled(connected)
        self.connect_btn.setText("RECONNECT TO OBS" if connected else "CONNECT TO OBS")

    def connect_obs(self):
        try:
            port = int(self.port.text().strip())
            if not 1 <= port <= 65535:
                raise ValueError("Port must be between 1 and 65535.")
            self.obs.connect(self.host.text().strip(), port, self.password.text())
            self.status.setText("● CONNECTED")
            self.status.setStyleSheet("color:#51d18a;font-weight:700")
            self.info.setText("Engine: OBS Studio\nControl: WebSocket v5\nOutput: Connected")
            self.set_connected_controls(True)
            self.refresh_scenes()
            self.refresh_output_status()
            self.status_timer.start()
        except Exception as exc:
            self.status.setText("● CONNECTION ERROR")
            self.status.setStyleSheet("color:#ff5555;font-weight:700")
            QMessageBox.critical(self, "OBS connection failed", str(exc))

    def refresh_scenes(self):
        try:
            selected = self.scenes.currentItem().text() if self.scenes.currentItem() else None
            names = self.obs.get_scenes()
            self.scenes.blockSignals(True)
            self.scenes.clear()
            self.scenes.addItems(names)
            target = selected if selected in names else self.obs.get_current_scene()
            matches = self.scenes.findItems(target, Qt.MatchExactly) if target else []
            if matches:
                self.scenes.setCurrentItem(matches[0])
            self.scenes.blockSignals(False)
            if target:
                self.load_scene_items(target)
        except Exception as exc:
            self.scenes.blockSignals(False)
            QMessageBox.warning(self, "Unable to load scenes", str(exc))

    def on_scene_selected(self, name):
        if not name or not self.obs.connected:
            return
        try:
            self.obs.set_scene(name)
            self.load_scene_items(name)
        except Exception as exc:
            QMessageBox.warning(self, "Scene switch failed", str(exc))

    def load_scene_items(self, scene_name):
        self.current_scene = scene_name
        self.scene_label.setText("Scene: " + scene_name)
        self.items.clear()
        for entry in self.obs.get_scene_items(scene_name):
            source_name = entry.get("sourceName", "Unknown source")
            source_type = entry.get("inputKind") or entry.get("sourceType") or "Scene item"
            item_id = entry.get("sceneItemId")
            item = QListWidgetItem(f"{source_name}  [{source_type}]")
            item.setData(Qt.UserRole, item_id)
            self.items.addItem(item)

    def remove_selected_item(self):
        item = self.items.currentItem()
        if item is None or self.current_scene is None:
            return
        item_id = item.data(Qt.UserRole)
        if item_id is None:
            return
        answer = QMessageBox.question(
            self, "Remove scene item",
            f"Remove '{item.text()}' from scene '{self.current_scene}'?"
        )
        if answer != QMessageBox.Yes:
            return
        try:
            self.obs.remove_scene_item(self.current_scene, int(item_id))
            self.load_scene_items(self.current_scene)
        except Exception as exc:
            QMessageBox.warning(self, "Unable to remove item", str(exc))

    def refresh_output_status(self):
        if not self.obs.connected:
            return
        try:
            state = self.obs.get_output_status()
            self.stream_btn.setText("STOP STREAM" if state["streaming"] else "START STREAM")
            self.record_btn.setText("STOP RECORDING" if state["recording"] else "START RECORDING")
        except Exception as exc:
            self.status_timer.stop()
            self.obs.disconnect()
            self.set_connected_controls(False)
            self.status.setText("● DISCONNECTED")
            self.status.setStyleSheet("color:#ff5555;font-weight:700")
            self.info.setText("OBS connection lost: " + str(exc))

    def toggle_stream(self):
        try:
            state = self.obs.get_output_status()["streaming"]
            self.obs.stop_stream() if state else self.obs.start_stream()
            self.refresh_output_status()
        except Exception as exc:
            QMessageBox.warning(self, "Streaming control failed", str(exc))

    def toggle_record(self):
        try:
            state = self.obs.get_output_status()["recording"]
            self.obs.stop_record() if state else self.obs.start_record()
            self.refresh_output_status()
        except Exception as exc:
            QMessageBox.warning(self, "Recording control failed", str(exc))
