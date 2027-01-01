import os

from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QLineEdit, QFileDialog, QMessageBox, QInputDialog,
    QGroupBox, QFormLayout, QComboBox, QSpinBox, QCheckBox, QSlider,
    QColorDialog, QScrollArea, QFrame
)
from PySide6.QtGui import QColor


class TickerControlWindow(QMainWindow):
    """Dedicated on-air controls for channel branding, ticker playlist and breaking news."""

    def __init__(self, engine_window):
        super().__init__()
        self.engine = engine_window
        self.server = engine_window.server
        self.obs = engine_window.obs
        self.settings = QSettings("Redadz19", "REDBOX-studio")
        self.setWindowTitle("REDBOX studio — News Ticker Control")
        self.resize(980, 760)
        self.setMinimumSize(760, 620)
        self.setStyleSheet(engine_window.styleSheet())

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("REDBOX  /  NEWS TICKER CONTROL")
        title.setStyleSheet("color:#ff454f;font-size:20pt;font-weight:900")
        header.addWidget(title)
        header.addStretch()
        self.obs_label = QLabel("OBS: DISCONNECTED")
        self.obs_label.setStyleSheet("color:#9ba1ac;font-weight:800")
        header.addWidget(self.obs_label)
        layout.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 4, 0, 4)
        content_layout.setSpacing(12)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        connection = QGroupBox("OBS CONNECTION")
        form = QFormLayout(connection)
        self.host = QLineEdit(self.settings.value("obs/host", "127.0.0.1"))
        self.port = QLineEdit(self.settings.value("obs/port", "4455"))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("WebSocket password")
        connect = QPushButton("CONNECT")
        connect.clicked.connect(self.connect_obs)
        row = QHBoxLayout()
        row.addWidget(self.host)
        row.addWidget(self.port)
        row.addWidget(self.password, 2)
        row.addWidget(connect)
        form.addRow("Host / Port / Password", row)
        connection.setMinimumHeight(92)
        content_layout.addWidget(connection)

        brand = QGroupBox("CHANNEL BRANDING")
        brand_form = QFormLayout(brand)
        brand_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        brand_form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        brand_form.setHorizontalSpacing(16)
        brand_form.setVerticalSpacing(10)
        logo_row = QHBoxLayout()
        self.logo_label = QLabel("No logo selected")
        self.logo_label.setObjectName("muted")
        choose = QPushButton("SELECT CHANNEL LOGO")
        clear = QPushButton("REMOVE")
        choose.clicked.connect(self.choose_logo)
        clear.clicked.connect(self.clear_logo)
        logo_row.addWidget(choose)
        logo_row.addWidget(clear)
        logo_row.addWidget(self.logo_label, 1)
        brand_form.addRow("Logo", logo_row)
        self.logo_position = QComboBox()
        for label, value in (("Top left", "top-left"), ("Top right", "top-right"),
                             ("Bottom left", "bottom-left"), ("Bottom right", "bottom-right")):
            self.logo_position.addItem(label, value)
        self.logo_position.currentIndexChanged.connect(self.publish)
        brand_form.addRow("Logo position", self.logo_position)
        self.logo_x = QSpinBox(); self.logo_x.setRange(-1920, 7680)
        self.logo_y = QSpinBox(); self.logo_y.setRange(-1080, 4320)
        self.logo_width = QSpinBox(); self.logo_width.setRange(1, 1920)
        self.logo_height = QSpinBox(); self.logo_height.setRange(1, 1080)
        self.logo_x.setSuffix(" px"); self.logo_y.setSuffix(" px")
        self.logo_width.setSuffix(" px"); self.logo_height.setSuffix(" px")
        for label, field, key, default in (("Logo X",self.logo_x,"ticker/logo_x",1716),("Logo Y",self.logo_y,"ticker/logo_y",24),("Logo width",self.logo_width,"ticker/logo_width",180),("Logo height",self.logo_height,"ticker/logo_height",110)):
            field.setValue(int(self.settings.value(key, default)))
            field.valueChanged.connect(self.publish)
            brand_form.addRow(label, field)
        separator_row = QHBoxLayout()
        self.separator_label = QLabel("No separator image selected")
        self.separator_path = self.settings.value("ticker/separator_image", None) or None
        choose_separator = QPushButton("SELECT SEPARATOR IMAGE")
        clear_separator = QPushButton("CLEAR")
        choose_separator.clicked.connect(self.choose_separator_image)
        clear_separator.clicked.connect(self.clear_separator_image)
        separator_row.addWidget(choose_separator); separator_row.addWidget(clear_separator); separator_row.addWidget(self.separator_label,1)
        brand_form.addRow("Independent separator image", separator_row)
        self.separator_size = QSpinBox()
        self.separator_size.setRange(12, 200); self.separator_size.setValue(int(self.settings.value("ticker/separator_logo_size",34)))
        self.separator_size.valueChanged.connect(self.publish)
        brand_form.addRow("Separator image size", self.separator_size)
        self.separator_text = QLineEdit(self.settings.value("ticker/separator_text", "◆"))
        self.separator_text.textChanged.connect(self.publish)
        brand_form.addRow("Text fallback separator", self.separator_text)
        self.logo_separator = QCheckBox("Use separator image between headlines")
        self.logo_separator.setChecked(bool(self.separator_path))
        self.logo_separator.toggled.connect(self.publish)
        brand_form.addRow("Image separator", self.logo_separator)
        for field in (self.logo_position, self.separator_text, self.separator_size, self.logo_x, self.logo_y, self.logo_width, self.logo_height):
            field.setMinimumHeight(34)
            field.setSizePolicy(field.sizePolicy().horizontalPolicy(), field.sizePolicy().verticalPolicy())
        for button in (choose, clear, choose_separator, clear_separator):
            button.setMinimumHeight(34)
        self.logo_label.setMinimumWidth(150)
        self.separator_label.setMinimumWidth(150)
        self.logo_label.setWordWrap(True)
        self.separator_label.setWordWrap(True)
        brand.setMinimumHeight(430)
        content_layout.addWidget(brand)

        playlist = QGroupBox("NEWS PLAYLIST")
        pl = QVBoxLayout(playlist)
        self.headlines = QListWidget()
        self.headlines.setAlternatingRowColors(True)
        self.headlines.setMinimumHeight(150)
        self.headlines.setWordWrap(True)
        self.headlines.setUniformItemSizes(False)
        pl.setContentsMargins(12, 18, 12, 12)
        pl.setSpacing(10)
        pl.addWidget(self.headlines, 1)
        actions = QHBoxLayout()
        for label, callback in (("+ ADD", self.add_headline), ("EDIT", self.edit_headline),
                                ("DELETE", self.delete_headline), ("MOVE UP", lambda: self.move(-1)),
                                ("MOVE DOWN", lambda: self.move(1))):
            b = QPushButton(label)
            b.clicked.connect(callback)
            actions.addWidget(b)
        pl.addLayout(actions)
        playlist.setMinimumHeight(235)
        content_layout.addWidget(playlist)

        ticker = QGroupBox("TICKER PLAYBACK")
        tf = QFormLayout(ticker)
        tf.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        tf.setVerticalSpacing(9)
        tf.setHorizontalSpacing(16)
        self.label_text = QLineEdit(self.settings.value("ticker/label_text", "LATEST NEWS"))
        self.label_text.textChanged.connect(self.publish)
        tf.addRow("Ticker label", self.label_text)
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(40, 500)
        self.speed.setValue(int(self.settings.value("ticker/speed", 120)))
        self.speed.valueChanged.connect(self.publish)
        tf.addRow("Scroll speed (px/s)", self.speed)
        self.direction = QComboBox()
        self.direction.addItem("Right to left (Arabic)", "rtl")
        self.direction.addItem("Left to right", "ltr")
        direction = self.direction.findData(self.settings.value("ticker/direction", "rtl"))
        self.direction.setCurrentIndex(max(0, direction))
        self.direction.currentIndexChanged.connect(self.publish)
        tf.addRow("Scroll direction", self.direction)
        for field in (self.label_text, self.direction):
            field.setMinimumHeight(38)
        ticker.setMinimumHeight(160)
        content_layout.addWidget(ticker)

        breaking = QGroupBox("BREAKING NEWS — PRIORITY OVERRIDE")
        bf = QFormLayout(breaking)
        bf.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        bf.setVerticalSpacing(9)
        bf.setHorizontalSpacing(16)
        self.breaking_text = QLineEdit()
        self.breaking_text.setPlaceholderText("Enter the breaking news headline")
        bf.addRow("Breaking headline", self.breaking_text)
        sound_row = QHBoxLayout()
        self.sound_label = QLabel("No alert sound selected")
        self.sound_label.setObjectName("muted")
        sound_btn = QPushButton("SELECT ALERT SOUND")
        clear_sound = QPushButton("CLEAR")
        sound_btn.clicked.connect(self.choose_sound)
        clear_sound.clicked.connect(self.clear_sound)
        sound_row.addWidget(sound_btn)
        sound_row.addWidget(clear_sound)
        sound_row.addWidget(self.sound_label, 1)
        bf.addRow("Audio alert", sound_row)
        self.sound_enabled = QCheckBox("Play selected sound when breaking news starts")
        self.sound_enabled.setChecked(True)
        self.sound_enabled.toggled.connect(self.publish)
        bf.addRow("Sound", self.sound_enabled)
        buttons = QHBoxLayout()
        self.start_breaking = QPushButton("ON AIR — BREAKING NEWS")
        self.start_breaking.setObjectName("primary")
        self.start_breaking.clicked.connect(self.start_breaking_news)
        self.stop_breaking = QPushButton("END BREAKING NEWS / RESUME TICKER")
        self.stop_breaking.clicked.connect(self.stop_breaking_news)
        buttons.addWidget(self.start_breaking)
        buttons.addWidget(self.stop_breaking)
        bf.addRow("On-air control", buttons)
        self.breaking_status = QLabel("NORMAL TICKER")
        self.breaking_status.setStyleSheet("color:#51d18a;font-weight:800")
        bf.addRow("Current state", self.breaking_status)
        self.breaking_text.setMinimumHeight(38)
        self.sound_label.setMinimumWidth(100)
        self.sound_label.setToolTip("Selected alert sound file")
        for button in (sound_btn, clear_sound, self.start_breaking, self.stop_breaking):
            button.setMinimumHeight(38)
        breaking.setMinimumHeight(270)
        content_layout.addWidget(breaking)

        footer = QHBoxLayout()
        self.advanced = QPushButton("OPEN ADVANCED GRAPHICS / LOWER THIRD")
        self.advanced.clicked.connect(self.engine.showNormal)
        footer.addWidget(self.advanced)
        footer.addStretch()
        add_obs = QPushButton("ADD TICKER TO OBS SCENE")
        add_obs.clicked.connect(self.add_to_obs)
        footer.addWidget(add_obs)
        layout.addLayout(footer)

        self.logo_path = self.settings.value("ticker/logo", None) or self.settings.value("ticker/logo_path", None)
        self.sound_path = self.settings.value("ticker/breaking_sound", None) or self.settings.value("ticker/breaking_sound_path", None)
        self._load_playlist()
        self._load_state()
        self.publish()

    def _load_playlist(self):
        headlines = self.settings.value("ticker/headlines", ["Welcome to REDBOX studio"])
        if isinstance(headlines, str):
            headlines = [headlines]
        self.headlines.addItems([str(x) for x in headlines])

    def _load_state(self):
        if self.logo_path and os.path.isfile(self.logo_path):
            self.logo_label.setText(os.path.basename(self.logo_path))
        else:
            self.logo_path = None
        if self.sound_path and os.path.isfile(self.sound_path):
            self.sound_label.setText(os.path.basename(self.sound_path))
        else:
            self.sound_path = None
        pos = self.settings.value("ticker/logo_position", "top-right")
        self.logo_position.setCurrentIndex(max(0, self.logo_position.findData(pos)))
        self.logo_separator.setChecked(self.settings.value("ticker/logo_separator", bool(self.separator_path), type=bool))
        if self.separator_path and not os.path.isfile(self.separator_path): self.separator_path = None
        self.separator_label.setText(os.path.basename(self.separator_path) if self.separator_path else "No separator image selected")
        # One-time migration from the original 24,24 default to the approved
        # top-right 1920x1080 default. Preserve coordinates after migration.
        if not self.settings.value("ticker/logo_coordinates_v2", False, type=bool):
            old_x = int(self.settings.value("ticker/logo_x", 24))
            old_y = int(self.settings.value("ticker/logo_y", 24))
            old_pos = self.settings.value("ticker/logo_position", "top-left")
            if old_x == 24 and old_y == 24 and old_pos == "top-left":
                self.logo_x.setValue(1716)
                self.logo_y.setValue(24)
                self.logo_position.setCurrentIndex(max(0, self.logo_position.findData("top-right")))
                self.settings.setValue("ticker/logo_x", 1716)
                self.settings.setValue("ticker/logo_y", 24)
                self.settings.setValue("ticker/logo_position", "top-right")
            self.settings.setValue("ticker/logo_coordinates_v2", True)
        self.logo_x.setValue(int(self.settings.value("ticker/logo_x", self.logo_x.value())))
        self.logo_y.setValue(int(self.settings.value("ticker/logo_y", self.logo_y.value())))
        self.logo_width.setValue(int(self.settings.value("ticker/logo_width",180))); self.logo_height.setValue(int(self.settings.value("ticker/logo_height",110)))
        self.separator_text.setText(self.settings.value("ticker/separator_text", "◆"))
        self.separator_size.setValue(int(self.settings.value("ticker/separator_logo_size", 34)))
        self.breaking_text.setText(self.settings.value("ticker/breaking_text", ""))
        self.sound_enabled.setChecked(self.settings.value("ticker/breaking_sound_enabled", True, type=bool))

    def publish(self, *_):
        items = [self.headlines.item(i).text().strip() for i in range(self.headlines.count())]
        self.server.update(
            headlines=[x for x in items if x],
            label_text=self.label_text.text().strip(),
            speed=self.speed.value(),
            direction=self.direction.currentData(),
            logo=self.logo_path,
            logo_position=self.logo_position.currentData(),
            logo_x=self.logo_x.value(), logo_y=self.logo_y.value(), logo_width=self.logo_width.value(), logo_height=self.logo_height.value(),
            separator_image=self.separator_path,
            logo_separator=self.logo_separator.isChecked(),
            separator_text=self.separator_text.text() or "◆",
            separator_logo_size=self.separator_size.value(),
            breaking_sound=self.sound_path,
            breaking_sound_enabled=self.sound_enabled.isChecked(),
        )
        self.settings.setValue("ticker/headlines", items)
        self.settings.setValue("ticker/label_text", self.label_text.text())
        self.settings.setValue("ticker/speed", self.speed.value())
        self.settings.setValue("ticker/direction", self.direction.currentData())
        self.settings.setValue("ticker/logo", self.logo_path or "")
        self.settings.setValue("ticker/logo_position", self.logo_position.currentData())
        self.settings.setValue("ticker/logo_x", self.logo_x.value()); self.settings.setValue("ticker/logo_y", self.logo_y.value())
        self.settings.setValue("ticker/logo_width", self.logo_width.value()); self.settings.setValue("ticker/logo_height", self.logo_height.value())
        self.settings.setValue("ticker/separator_image", self.separator_path or "")
        self.settings.setValue("ticker/logo_separator", self.logo_separator.isChecked())
        self.settings.setValue("ticker/separator_text", self.separator_text.text())
        self.settings.setValue("ticker/separator_logo_size", self.separator_size.value())
        self.settings.setValue("ticker/breaking_sound", self.sound_path or "")
        self.settings.setValue("ticker/breaking_text", self.breaking_text.text())
        self.settings.setValue("ticker/breaking_sound_enabled", self.sound_enabled.isChecked())
        self.settings.sync()

    def choose_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select channel logo", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if path:
            self.logo_path = path
            self.logo_label.setText(os.path.basename(path))
            self.publish()

    def clear_logo(self):
        self.logo_path = None
        self.logo_label.setText("No logo selected")
        self.publish()

    def choose_separator_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select independent headline separator image", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if path:
            self.separator_path = path
            self.separator_label.setText(os.path.basename(path))
            self.logo_separator.setChecked(True)
            self.publish()

    def clear_separator_image(self):
        self.separator_path = None
        self.separator_label.setText("No separator image selected")
        self.logo_separator.setChecked(False)
        self.publish()

    def choose_sound(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select breaking-news sound", "", "Audio (*.wav *.mp3 *.ogg *.aac)")
        if path:
            self.sound_path = path
            self.sound_label.setText(os.path.basename(path))
            self.publish()

    def clear_sound(self):
        self.sound_path = None
        self.sound_label.setText("No alert sound selected")
        self.publish()

    def add_headline(self):
        value, ok = QInputDialog.getText(self, "Add headline", "News headline:")
        if ok and value.strip():
            self.headlines.addItem(value.strip())
            self.publish()

    def edit_headline(self):
        item = self.headlines.currentItem()
        if not item:
            return
        value, ok = QInputDialog.getText(self, "Edit headline", "News headline:", text=item.text())
        if ok and value.strip():
            item.setText(value.strip())
            self.publish()

    def delete_headline(self):
        row = self.headlines.currentRow()
        if row >= 0:
            self.headlines.takeItem(row)
            self.publish()

    def move(self, delta):
        row = self.headlines.currentRow()
        target = row + delta
        if row < 0 or target < 0 or target >= self.headlines.count():
            return
        item = self.headlines.takeItem(row)
        self.headlines.insertItem(target, item)
        self.headlines.setCurrentRow(target)
        self.publish()

    def connect_obs(self):
        try:
            self.obs.connect(self.host.text().strip(), int(self.port.text().strip()), self.password.text())
            self.obs_label.setText("OBS: CONNECTED")
            self.obs_label.setStyleSheet("color:#51d18a;font-weight:800")
        except Exception as exc:
            QMessageBox.warning(self, "OBS connection failed", str(exc))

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

    def start_breaking_news(self):
        text = self.breaking_text.text().strip()
        if not text:
            QMessageBox.information(self, "Breaking news", "Enter the breaking-news headline first.")
            return
        self.publish()
        self.server.update(breaking_news_active=True, breaking_news_text=text,
                           breaking_sound=self.sound_path,
                           breaking_sound_enabled=self.sound_enabled.isChecked())
        self.breaking_status.setText("BREAKING NEWS — ON AIR")
        self.breaking_status.setStyleSheet("color:#ff5965;font-weight:900")
        self.start_breaking.setEnabled(False)

    def stop_breaking_news(self):
        self.server.update(breaking_news_active=False, breaking_news_text="")
        self.breaking_status.setText("NORMAL TICKER")
        self.breaking_status.setStyleSheet("color:#51d18a;font-weight:800")
        self.start_breaking.setEnabled(True)

    def closeEvent(self, event):
        self.publish()
        # The ticker control is the primary window and owns application
        # shutdown for the shared overlay server.
        self.server.stop()
        self.obs.disconnect()
        self.engine.obs.disconnect()
        super().closeEvent(event)
