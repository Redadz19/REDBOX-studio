import base64
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFrame, QLineEdit, QMessageBox, QSplitter,
    QInputDialog, QFileDialog, QComboBox, QSlider, QScrollArea
)
from app.obs.engine import ObsController

STYLE = """
QWidget { background:#15171b; color:#e8e9ec; font-family:Segoe UI; font-size:10pt; }
QFrame#panel { background:#202329; border:1px solid #30343c; border-radius:8px; }
QLabel#brand { color:#ff3434; font-size:20pt; font-weight:800; letter-spacing:2px; }
QLabel#muted { color:#9ba1ac; }
QPushButton { background:#303640; border:0; border-radius:5px; padding:8px 11px; }
QPushButton:hover { background:#414956; }
QPushButton:disabled { color:#68707c; background:#252930; }
QPushButton#primary { background:#d92732; font-weight:700; }
QLineEdit, QListWidget, QComboBox { background:#111317; border:1px solid #363b44; border-radius:5px; padding:6px; }
QListWidget::item:selected { background:#713039; }
QSlider::groove:horizontal { height:5px; background:#3b414b; }
QSlider::handle:horizontal { background:#e43b46; width:12px; margin:-5px 0; border-radius:6px; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("REDBOX studio")
        self.resize(1500, 900)
        self.setMinimumSize(1120, 720)
        self.obs = ObsController()
        self.current_scene = None
        self.audio_controls = {}
        self.setStyleSheet(STYLE)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(16, 14, 16, 14)
        outer.setSpacing(9)

        header = QHBoxLayout()
        brand = QLabel("REDBOX")
        brand.setObjectName("brand")
        sub = QLabel("STUDIO  /  LIVE PRODUCTION")
        sub.setObjectName("muted")
        header.addWidget(brand)
        header.addWidget(sub)
        header.addStretch()
        self.status = QLabel("● DISCONNECTED")
        self.status.setStyleSheet("color:#ff5555;font-weight:700")
        header.addWidget(self.status)
        outer.addLayout(header)

        connectbar = QHBoxLayout()
        self.host = QLineEdit("127.0.0.1")
        self.port = QLineEdit("4455")
        self.port.setMaximumWidth(75)
        self.password = QLineEdit()
        self.password.setPlaceholderText("OBS WebSocket password")
        self.password.setEchoMode(QLineEdit.Password)
        self.connect_btn = QPushButton("CONNECT TO OBS")
        self.connect_btn.setObjectName("primary")
        self.connect_btn.clicked.connect(self.connect_obs)
        for label, widget in (("HOST", self.host), ("PORT", self.port), ("PASSWORD", self.password)):
            connectbar.addWidget(QLabel(label))
            connectbar.addWidget(widget)
        connectbar.addWidget(self.connect_btn)
        outer.addLayout(connectbar)

        tools = QHBoxLayout()
        for caption, callback in (
            ("+ CAMERA", self.add_camera),
            ("+ SCREEN", self.add_screen),
            ("+ VIDEO", self.add_video),
            ("+ TITLE", self.add_title),
            ("+ LOGO", self.add_logo),
        ):
            btn = QPushButton(caption)
            btn.clicked.connect(callback)
            tools.addWidget(btn)
            setattr(self, "tool_" + caption[2:].lower(), btn)
        tools.addStretch()
        tools.addWidget(QLabel("TRANSITION"))
        self.transition = QComboBox()
        self.transition.setMinimumWidth(150)
        self.transition.currentTextChanged.connect(self.change_transition)
        tools.addWidget(self.transition)
        outer.addLayout(tools)

        split = QSplitter(Qt.Horizontal)
        scenes_panel = self.panel("SCENES")
        sl = scenes_panel.layout()
        self.scenes = QListWidget()
        self.scenes.currentTextChanged.connect(self.on_scene_selected)
        sl.addWidget(self.scenes, 1)
        refresh = QPushButton("REFRESH SCENES")
        refresh.clicked.connect(self.refresh_scenes)
        sl.addWidget(refresh)
        split.addWidget(scenes_panel)

        center = self.panel("PROGRAM PREVIEW")
        cl = center.layout()
        self.preview = QLabel("Connect to OBS to display the program output")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(500, 350)
        self.preview.setStyleSheet("background:#08090c;border:1px solid #343943;color:#89919e")
        cl.addWidget(self.preview, 1)
        self.preview_note = QLabel("Preview refreshes from OBS screenshots; it is not a native embedded video surface.")
        self.preview_note.setObjectName("muted")
        self.preview_note.setWordWrap(True)
        cl.addWidget(self.preview_note)
        actions = QHBoxLayout()
        self.stream_btn = QPushButton("START STREAM")
        self.stream_btn.setObjectName("primary")
        self.stream_btn.clicked.connect(self.toggle_stream)
        self.record_btn = QPushButton("START RECORDING")
        self.record_btn.clicked.connect(self.toggle_record)
        actions.addWidget(self.stream_btn)
        actions.addWidget(self.record_btn)
        cl.addLayout(actions)
        split.addWidget(center)

        right = self.panel("SCENE & AUDIO")
        rl = right.layout()
        rl.addWidget(QLabel("Scene sources"))
        self.items = QListWidget()
        rl.addWidget(self.items, 1)
        self.remove_item_btn = QPushButton("REMOVE SELECTED SOURCE")
        self.remove_item_btn.clicked.connect(self.remove_selected_item)
        rl.addWidget(self.remove_item_btn)
        rl.addWidget(QLabel("Audio mixer"))
        self.audio_area = QScrollArea()
        self.audio_area.setWidgetResizable(True)
        self.audio_area.setMinimumHeight(170)
        self.audio_host = QWidget()
        self.audio_layout = QVBoxLayout(self.audio_host)
        self.audio_layout.setContentsMargins(2, 2, 2, 2)
        self.audio_area.setWidget(self.audio_host)
        rl.addWidget(self.audio_area)
        self.info = QLabel("OBS WebSocket v5  •  Not connected")
        self.info.setObjectName("muted")
        self.info.setWordWrap(True)
        rl.addWidget(self.info)
        split.addWidget(right)
        split.setSizes([210, 760, 340])
        outer.addWidget(split, 1)

        self.set_connected_controls(False)
        self.status_timer = QTimer(self)
        self.status_timer.setInterval(2000)
        self.status_timer.timeout.connect(self.refresh_output_status)
        self.preview_timer = QTimer(self)
        self.preview_timer.setInterval(1200)
        self.preview_timer.timeout.connect(self.refresh_preview)

    def panel(self, title):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        label = QLabel(title)
        label.setStyleSheet("color:#ff4545;font-weight:800;letter-spacing:1px")
        layout.addWidget(label)
        return frame

    def set_connected_controls(self, connected):
        for name in ("scenes", "stream_btn", "record_btn", "remove_item_btn",
                     "tool_camera", "tool_screen", "tool_video", "tool_title", "tool_logo",
                     "transition"):
            widget = getattr(self, name, None)
            if widget:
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
            self.info.setText("OBS connected  •  WebSocket v5")
            self.set_connected_controls(True)
            self.refresh_scenes()
            self.refresh_transitions()
            self.refresh_audio()
            self.refresh_output_status()
            self.status_timer.start()
            self.preview_timer.start()
        except Exception as exc:
            QMessageBox.critical(self, "OBS connection failed", str(exc))

    def refresh_scenes(self):
        try:
            names = self.obs.get_scenes()
            current = self.obs.get_current_scene()
            self.scenes.blockSignals(True)
            self.scenes.clear()
            self.scenes.addItems(names)
            found = self.scenes.findItems(current, Qt.MatchExactly)
            if found:
                self.scenes.setCurrentItem(found[0])
            self.scenes.blockSignals(False)
            if current:
                self.load_scene_items(current)
        except Exception as exc:
            self.scenes.blockSignals(False)
            QMessageBox.warning(self, "Scenes", str(exc))

    def on_scene_selected(self, name):
        if not name or not self.obs.connected:
            return
        try:
            self.obs.set_scene(name)
            self.load_scene_items(name)
        except Exception as exc:
            QMessageBox.warning(self, "Scene switch", str(exc))

    def load_scene_items(self, scene):
        self.current_scene = scene
        self.items.clear()
        for entry in self.obs.get_scene_items(scene):
            name = entry.get("sourceName", "Unknown")
            kind = entry.get("inputKind") or entry.get("sourceType") or "Scene item"
            row = QListWidgetItem(f"{name}  [{kind}]")
            row.setData(Qt.UserRole, entry.get("sceneItemId"))
            self.items.addItem(row)

    def add_source(self, label, kind, settings):
        if not self.current_scene:
            QMessageBox.information(self, "Select a scene", "Select a scene before adding a source.")
            return
        name, ok = QInputDialog.getText(self, "Add " + label, "Source name:")
        if not ok or not name.strip():
            return
        try:
            self.obs.add_input(self.current_scene, name.strip(), kind, settings)
            self.load_scene_items(self.current_scene)
        except Exception as exc:
            QMessageBox.warning(self, "Add source failed", str(exc))

    def add_camera(self):
        device, ok = QInputDialog.getText(self, "Camera source", "DirectShow device name (as shown in OBS):")
        if ok and device.strip():
            self.add_source("Camera", "dshow_input", {"video_device_id": device.strip()})

    def add_screen(self):
        self.add_source("Display capture", "monitor_capture", {})

    def add_video(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select video", "", "Video files (*.mp4 *.mov *.mkv *.avi);;All files (*.*)")
        if path:
            self.add_source("Video", "ffmpeg_source", {"local_file": path, "is_local_file": True, "looping": True, "restart_on_activate": True})

    def add_title(self):
        title, ok = QInputDialog.getText(self, "Title overlay", "Text to display:")
        if ok and title.strip():
            self.add_source("Title", "text_gdiplus_v2", {
                "text": title.strip(), "font": {"face": "Arial", "size": 42, "style": "Bold"},
                "color": 4294967295, "bk_color": 0, "outline": True,
                "outline_color": 4278190080, "outline_size": 2
            })

    def add_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select logo", "", "Images (*.png *.jpg *.jpeg *.bmp);;All files (*.*)")
        if path:
            self.add_source("Logo", "image_source", {"file": path})

    def remove_selected_item(self):
        row = self.items.currentItem()
        if row is None or row.data(Qt.UserRole) is None:
            return
        if QMessageBox.question(self, "Remove source", "Remove selected source from this scene?") != QMessageBox.Yes:
            return
        try:
            self.obs.remove_scene_item(self.current_scene, int(row.data(Qt.UserRole)))
            self.load_scene_items(self.current_scene)
        except Exception as exc:
            QMessageBox.warning(self, "Remove source failed", str(exc))

    def refresh_transitions(self):
        self.transition.blockSignals(True)
        self.transition.clear()
        for item in self.obs.get_transitions():
            self.transition.addItem(item.get("transitionName", ""))
        self.transition.blockSignals(False)

    def change_transition(self, name):
        if name and self.obs.connected:
            try:
                self.obs.set_transition(name)
            except Exception as exc:
                QMessageBox.warning(self, "Transition", str(exc))

    def refresh_audio(self):
        while self.audio_layout.count():
            child = self.audio_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.audio_controls.clear()
        for source in self.obs.get_inputs():
            kind = source.get("inputKind", "")
            if not any(token in kind for token in ("audio", "wasapi", "pulse", "coreaudio")):
                continue
            name = source.get("inputName", "")
            line = QHBoxLayout()
            mute = QPushButton("MUTE")
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 150)
            slider.setValue(100)
            mute.clicked.connect(lambda checked=False, n=name, b=mute: self.toggle_mute(n, b))
            slider.valueChanged.connect(lambda value, n=name: self.set_volume(n, value))
            line.addWidget(QLabel(name))
            line.addWidget(mute)
            line.addWidget(slider, 1)
            self.audio_layout.addLayout(line)
            self.audio_controls[name] = (mute, slider)

    def toggle_mute(self, name, button):
        try:
            muted = not self.obs.get_input_mute(name).input_muted
            self.obs.set_input_mute(name, muted)
            button.setText("UNMUTE" if muted else "MUTE")
        except Exception as exc:
            QMessageBox.warning(self, "Audio mute", str(exc))

    def set_volume(self, name, value):
        try:
            self.obs.set_input_volume(name, value / 100.0)
        except Exception as exc:
            self.status.setToolTip(str(exc))

    def refresh_preview(self):
        if not self.current_scene or not self.obs.connected:
            return
        try:
            encoded = self.obs.get_screenshot(self.current_scene, 960)
            raw = encoded.split(",", 1)[1] if "," in encoded else encoded
            pixmap = QPixmap()
            if pixmap.loadFromData(base64.b64decode(raw)):
                self.preview.setPixmap(pixmap.scaled(
                    self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                ))
        except Exception as exc:
            self.preview.setToolTip("Preview unavailable: " + str(exc))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.obs.connected:
            self.refresh_preview()

    def refresh_output_status(self):
        if not self.obs.connected:
            return
        try:
            state = self.obs.get_output_status()
            self.stream_btn.setText("STOP STREAM" if state["streaming"] else "START STREAM")
            self.record_btn.setText("STOP RECORDING" if state["recording"] else "START RECORDING")
        except Exception as exc:
            self.status_timer.stop()
            self.preview_timer.stop()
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
            QMessageBox.warning(self, "Streaming", str(exc))

    def toggle_record(self):
        try:
            state = self.obs.get_output_status()["recording"]
            self.obs.stop_record() if state else self.obs.start_record()
            self.refresh_output_status()
        except Exception as exc:
            QMessageBox.warning(self, "Recording", str(exc))
