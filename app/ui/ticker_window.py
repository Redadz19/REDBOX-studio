import json
import os

from PySide6.QtCore import Qt, QTimer, QSettings
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QLineEdit, QMessageBox, QInputDialog, QFileDialog,
    QSlider, QComboBox, QSpinBox, QGroupBox, QColorDialog,
    QFontComboBox, QCheckBox, QFormLayout, QScrollArea
)
from app.obs.engine import ObsController
from app.ticker.server import TickerServer


STYLE = """
QWidget{background:#15171b;color:#e8e9ec;font-family:Segoe UI;font-size:10pt}
QGroupBox{border:1px solid #343943;border-radius:8px;margin-top:12px;padding:12px;font-weight:700;color:#f05a65}
QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 5px}
QLineEdit,QListWidget,QComboBox,QSpinBox,QFontComboBox{background:#20242b;color:#f5f6f8;border:1px solid #596170;border-radius:6px;padding:7px;min-height:25px}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QFontComboBox:focus{border:1px solid #299be6;background:#252b34}
QComboBox::drop-down{width:28px;border-left:1px solid #596170;background:#303743;border-top-right-radius:6px;border-bottom-right-radius:6px}
QComboBox QAbstractItemView{background:#252a32;color:#ffffff;selection-background-color:#167fc0;selection-color:#ffffff;border:1px solid #687384;padding:5px}
QSpinBox::up-button,QSpinBox::down-button{width:22px;background:#303743;border-left:1px solid #596170}
QLabel{color:#f0f1f4}
QFormLayout{spacing:9px}
QCheckBox{spacing:9px;padding:4px}
QCheckBox::indicator{width:18px;height:18px}
QCheckBox::indicator:unchecked{border:1px solid #8993a3;background:#20242b;border-radius:4px}
QCheckBox::indicator:checked{border:1px solid #1688d4;background:#1688d4;border-radius:4px}
QScrollArea{border:0;background:transparent}
QToolTip{background:#303743;color:#ffffff;border:1px solid #687384;padding:6px}
QPushButton{background:#303640;border:0;border-radius:5px;padding:8px 11px}
QPushButton:hover{background:#414956}
QPushButton#primary{background:#d92732;font-weight:800}
QPushButton#colorButton{min-width:76px;font-weight:700}
QLabel#brand{color:#ff454f;font-size:23pt;font-weight:900;letter-spacing:2px}
QLabel#muted{color:#9ba1ac}
QSlider::groove:horizontal{height:5px;background:#3b414b}
QSlider::handle:horizontal{background:#e43b46;width:14px;margin:-5px 0;border-radius:7px}
"""


PRESETS = {
    "Breaking News": {"background": "#171a20", "accent": "#e32636", "text_color": "#ffffff", "label_text": "BREAKING NEWS"},
    "General News": {"background": "#142b45", "accent": "#1688d4", "text_color": "#ffffff", "label_text": "LATEST NEWS"},
    "Sports": {"background": "#142c22", "accent": "#20a66b", "text_color": "#ffffff", "label_text": "SPORTS"},
    "Business": {"background": "#25233b", "accent": "#a58bdb", "text_color": "#ffffff", "label_text": "BUSINESS"},
    "Minimal": {"background": "#f1f2f4", "accent": "#252a32", "text_color": "#171a20", "label_text": "NEWS"},
}


class TickerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("REDBOX studio — Advanced Graphics / Lower Third")
        self.resize(1440, 960)
        self.setMinimumSize(1180, 820)
        self.obs = ObsController()
        self.server = TickerServer()
        self.server.start()
        self.settings = QSettings("Redadz19", "REDBOX-studio")
        self.logo_path = None
        self.status_image_path = None
        self.breaking_sound_path = None
        self.breaking_active = False
        self.colors = {"background": "#171a20", "accent": "#e32636", "text_color": "#ffffff"}
        self.setStyleSheet(STYLE)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        header = QHBoxLayout()
        brand = QLabel("REDBOX")
        brand.setObjectName("brand")
        subtitle = QLabel("ADVANCED GRAPHICS  /  LOWER THIRD DESIGNER")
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
        for label, callback in (
            ("+ ADD", self.add_headline), ("EDIT", self.edit_headline),
            ("DELETE", self.remove_headline), ("MOVE UP", lambda: self.move_headline(-1)),
            ("MOVE DOWN", lambda: self.move_headline(1))
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            add_row.addWidget(button)
        hl.addLayout(add_row)
        body.addWidget(headlines_box, 3)

        design_box = QGroupBox("VISUAL DESIGN")
        design = QVBoxLayout(design_box)
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)
        self.preset = QComboBox()
        self.preset.addItems(PRESETS.keys())
        self.preset.currentTextChanged.connect(self.apply_preset)
        form.addRow("Design template", self.preset)

        self.label_text = QLineEdit("LATEST NEWS")
        self.label_text.textChanged.connect(self.publish_state)
        form.addRow("Ticker label", self.label_text)

        self.font_family = QFontComboBox()
        self.font_family.currentFontChanged.connect(self.publish_state)
        form.addRow("Text font", self.font_family)

        self.font_size = QSpinBox()
        self.font_size.setRange(14, 64)
        self.font_size.setMinimumWidth(130)
        self.font_size.setValue(30)
        self.font_size.valueChanged.connect(self.publish_state)
        form.addRow("Font size (px)", self.font_size)

        self.bold_text = QCheckBox("Bold headline text")
        self.bold_text.setChecked(True)
        self.bold_text.toggled.connect(self.publish_state)
        form.addRow("Font weight", self.bold_text)

        self.direction = QComboBox()
        self.direction.addItem("Right to left (Arabic)", "rtl")
        self.direction.addItem("Left to right", "ltr")
        self.direction.currentIndexChanged.connect(self.publish_state)
        form.addRow("Scroll direction", self.direction)

        self.lower_text_direction = QComboBox()
        self.lower_text_direction.addItem("Auto-detect (recommended)", "auto")
        self.lower_text_direction.addItem("Right to left (RTL)", "rtl")
        self.lower_text_direction.addItem("Left to right (LTR)", "ltr")
        self.lower_text_direction.currentIndexChanged.connect(self.publish_state)
        form.addRow("Lower-third text direction", self.lower_text_direction)

        self.number_style = QComboBox()
        self.number_style.addItem("Western digits (123)", "latn")
        self.number_style.addItem("Arabic-Indic digits (١٢٣)", "arab")
        self.number_style.addItem("Eastern Arabic digits (۱۲۳)", "arabext")
        self.number_style.currentIndexChanged.connect(self.publish_state)
        form.addRow("Digit display", self.number_style)

        speed_row = QHBoxLayout()
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(40, 500)
        self.speed.setValue(120)
        self.speed.valueChanged.connect(self.on_speed_changed)
        self.speed_label = QLabel("120 px/s")
        speed_row.addWidget(self.speed, 1)
        speed_row.addWidget(self.speed_label)
        form.addRow("Scroll speed", speed_row)

        self.height = QSpinBox()
        self.height.setRange(48, 180)
        self.height.setMinimumWidth(130)
        self.height.setValue(76)
        self.height.valueChanged.connect(self.publish_state)
        form.addRow("Ticker height (px)", self.height)
        design.addLayout(form)

        colors_row = QHBoxLayout()
        self.color_buttons = {}
        for key, caption in (("background", "BACKGROUND"), ("accent", "ACCENT"), ("text_color", "TEXT")):
            button = QPushButton(caption)
            button.setObjectName("colorButton")
            button.clicked.connect(lambda checked=False, k=key: self.choose_color(k))
            self.color_buttons[key] = button
            colors_row.addWidget(button)
        design.addLayout(colors_row)

        logo_row = QHBoxLayout()
        choose_logo = QPushButton("CHOOSE CHANNEL LOGO")
        remove_logo = QPushButton("REMOVE LOGO")
        choose_logo.clicked.connect(self.choose_logo)
        remove_logo.clicked.connect(self.clear_logo)
        logo_row.addWidget(choose_logo)
        logo_row.addWidget(remove_logo)
        design.addLayout(logo_row)
        self.logo_position = QComboBox()
        self.logo_position.addItem("Top left", "top-left")
        self.logo_position.addItem("Top right", "top-right")
        self.logo_position.addItem("Bottom left", "bottom-left")
        self.logo_position.addItem("Bottom right", "bottom-right")
        self.logo_position.currentIndexChanged.connect(self.publish_state)
        logo_position_row = QHBoxLayout()
        logo_position_row.addWidget(QLabel("Channel logo corner"))
        logo_position_row.addWidget(self.logo_position)
        design.addLayout(logo_position_row)

        self.logo_label = QLabel("No channel logo selected (transparent PNG recommended)")
        self.logo_label.setObjectName("muted")
        self.logo_label.setToolTip("The channel logo is displayed independently in the selected screen corner.")
        self.logo_label.setWordWrap(True)
        design.addWidget(self.logo_label)

        self.logo_separator = QCheckBox("Use channel logo between headlines")
        self.logo_separator.setToolTip("Uses the selected channel logo as the separator between ticker headlines.")
        self.logo_separator.toggled.connect(self.publish_state)
        design.addWidget(self.logo_separator)

        separator_size_row = QHBoxLayout()
        separator_size_row.addWidget(QLabel("Separator logo size"))
        self.separator_logo_size = QSpinBox()
        self.separator_logo_size.setRange(12, 100)
        self.separator_logo_size.setValue(34)
        self.separator_logo_size.setSuffix(" px")
        self.separator_logo_size.valueChanged.connect(self.publish_state)
        separator_size_row.addWidget(self.separator_logo_size)
        separator_size_row.addStretch()
        design.addLayout(separator_size_row)

        status_box = QGroupBox("PROGRAM STATUS")
        status_form = QFormLayout(status_box)
        status_form.setHorizontalSpacing(14)
        status_form.setVerticalSpacing(9)
        self.status_value = QComboBox()
        self.status_value.addItem("LIVE / مباشر", "LIVE")
        self.status_value.addItem("REPLAY / إعادة", "REPLAY")
        self.status_value.addItem("RECORDED / مسجل", "RECORDED")
        self.status_value.currentIndexChanged.connect(self.on_status_preset_changed)
        status_form.addRow("Status preset", self.status_value)

        self.status_text = QLineEdit("LIVE")
        self.status_text.setPlaceholderText("Enter status text, e.g. LIVE / مباشر")
        self.status_text.textChanged.connect(self.publish_state)
        status_form.addRow("Custom text", self.status_text)

        self.status_mode = QComboBox()
        self.status_mode.addItem("Display as text", "text")
        self.status_mode.addItem("Use imported image", "image")
        self.status_mode.currentIndexChanged.connect(self.on_status_mode_changed)
        status_form.addRow("Display type", self.status_mode)

        status_image_row = QHBoxLayout()
        choose_status_image = QPushButton("IMPORT STATUS IMAGE")
        clear_status_image = QPushButton("CLEAR IMAGE")
        self.choose_status_image_btn = choose_status_image
        self.clear_status_image_btn = clear_status_image
        choose_status_image.clicked.connect(self.choose_status_image)
        clear_status_image.clicked.connect(self.clear_status_image)
        status_image_row.addWidget(choose_status_image)
        status_image_row.addWidget(clear_status_image)
        status_form.addRow("Image file", status_image_row)

        self.status_image_label = QLabel("No status image selected")
        self.status_image_label.setObjectName("muted")
        self.status_image_label.setWordWrap(True)
        status_form.addRow("Selected image", self.status_image_label)

        self.status_box_size = QSpinBox()
        self.status_box_size.setRange(20, 140)
        self.status_box_size.setValue(54)
        self.status_box_size.setSuffix(" px")
        self.status_box_size.valueChanged.connect(self.publish_state)
        status_form.addRow("Status image height", self.status_box_size)
        design.addWidget(status_box)

        breaking_box = QGroupBox("BREAKING NEWS — MANUAL CONTROL")
        breaking_form = QFormLayout(breaking_box)
        self.breaking_text = QLineEdit()
        self.breaking_text.setPlaceholderText("Enter the breaking-news headline")
        self.breaking_text.textChanged.connect(self.publish_state)
        breaking_form.addRow("Breaking headline", self.breaking_text)
        sound_row = QHBoxLayout()
        choose_breaking_sound = QPushButton("SELECT ALERT SOUND")
        clear_breaking_sound = QPushButton("CLEAR")
        choose_breaking_sound.clicked.connect(self.choose_breaking_sound)
        clear_breaking_sound.clicked.connect(self.clear_breaking_sound)
        sound_row.addWidget(choose_breaking_sound)
        sound_row.addWidget(clear_breaking_sound)
        breaking_form.addRow("Audio alert", sound_row)
        self.breaking_sound_label = QLabel("No alert sound selected")
        self.breaking_sound_label.setObjectName("muted")
        self.breaking_sound_label.setWordWrap(True)
        breaking_form.addRow("Selected audio", self.breaking_sound_label)
        self.breaking_sound_enabled = QCheckBox("Play alert sound when breaking news starts")
        self.breaking_sound_enabled.setChecked(True)
        self.breaking_sound_enabled.toggled.connect(self.publish_state)
        breaking_form.addRow("Sound behavior", self.breaking_sound_enabled)
        breaking_actions = QHBoxLayout()
        self.breaking_start_btn = QPushButton("ON AIR — BREAKING NEWS")
        self.breaking_start_btn.setObjectName("primary")
        self.breaking_start_btn.clicked.connect(self.start_breaking_news)
        self.breaking_end_btn = QPushButton("END BREAKING NEWS / RESUME TICKER")
        self.breaking_end_btn.clicked.connect(self.end_breaking_news)
        breaking_actions.addWidget(self.breaking_start_btn)
        breaking_actions.addWidget(self.breaking_end_btn)
        breaking_form.addRow("Operator control", breaking_actions)
        self.breaking_status = QLabel("STATUS: NORMAL TICKER")
        self.breaking_status.setObjectName("muted")
        breaking_form.addRow("On-air status", self.breaking_status)
        design.addWidget(breaking_box)

        status_hint = QLabel("Choose LIVE, REPLAY or RECORDED. You can display editable text or an imported graphic.")
        status_hint.setObjectName("muted")
        status_hint.setWordWrap(True)
        design.addWidget(status_hint)

        lower_box = QGroupBox("LOWER THIRD — NAME & TITLE")
        lower_form = QFormLayout(lower_box)
        lower_form.setHorizontalSpacing(14)
        lower_form.setVerticalSpacing(9)
        self.lower_enabled = QCheckBox("Show lower-third graphic")
        self.lower_enabled.toggled.connect(self.publish_state)
        lower_form.addRow("On-air visibility", self.lower_enabled)
        self.lower_name = QLineEdit()
        self.lower_name.setPlaceholderText("Person name / guest name")
        self.lower_name.textChanged.connect(self.publish_state)
        lower_form.addRow("Main line", self.lower_name)
        self.lower_title = QLineEdit()
        self.lower_title.setPlaceholderText("Role, title or location")
        self.lower_title.textChanged.connect(self.publish_state)
        lower_form.addRow("Second line", self.lower_title)
        self.lower_kicker = QLineEdit()
        self.lower_kicker.setPlaceholderText("Optional third line / programme")
        self.lower_kicker.textChanged.connect(self.publish_state)
        lower_form.addRow("Third line", self.lower_kicker)
        self.lower_portrait_path = None
        portrait_row = QHBoxLayout()
        choose_portrait = QPushButton("IMPORT PORTRAIT")
        clear_portrait = QPushButton("CLEAR")
        choose_portrait.clicked.connect(self.choose_lower_portrait)
        clear_portrait.clicked.connect(self.clear_lower_portrait)
        portrait_row.addWidget(choose_portrait)
        portrait_row.addWidget(clear_portrait)
        lower_form.addRow("Portrait image", portrait_row)
        self.lower_portrait_label = QLabel("No portrait selected")
        self.lower_portrait_label.setObjectName("muted")
        self.lower_portrait_label.setWordWrap(True)
        lower_form.addRow("Selected portrait", self.lower_portrait_label)
        self.lower_position = QComboBox()
        self.lower_position.addItem("Bottom left", "bottom-left")
        self.lower_position.addItem("Bottom right", "bottom-right")
        self.lower_position.currentIndexChanged.connect(self.publish_state)
        lower_form.addRow("Screen position", self.lower_position)

        self.lower_template = QComboBox()
        self.lower_template.addItem("Guest — classic nameplate", "guest")
        self.lower_template.addItem("Reporter — field report", "reporter")
        self.lower_template.addItem("Presenter — studio", "presenter")
        self.lower_template.addItem("Analyst — compact", "analyst")
        self.lower_template.currentIndexChanged.connect(self.publish_state)
        lower_form.addRow("Graphic template", self.lower_template)

        self.lower_animation = QComboBox()
        self.lower_animation.addItem("Slide in / out", "slide")
        self.lower_animation.addItem("Fade in / out", "fade")
        self.lower_animation.addItem("Quick rise", "rise")
        self.lower_animation.currentIndexChanged.connect(self.publish_state)
        lower_form.addRow("Entrance animation", self.lower_animation)

        self.lower_profiles = {}
        self.lower_preset_combo = QComboBox()
        self.lower_preset_combo.addItem("Select saved profile…", "")
        self.lower_preset_combo.currentIndexChanged.connect(self.load_lower_profile)
        lower_form.addRow("Saved profiles", self.lower_preset_combo)
        profile_actions = QHBoxLayout()
        save_profile_btn = QPushButton("SAVE AS PROFILE")
        load_profile_btn = QPushButton("LOAD SELECTED")
        delete_profile_btn = QPushButton("DELETE PROFILE")
        save_profile_btn.clicked.connect(self.save_lower_profile)
        load_profile_btn.clicked.connect(self.load_selected_lower_profile)
        delete_profile_btn.clicked.connect(self.delete_lower_profile)
        profile_actions.addWidget(save_profile_btn)
        profile_actions.addWidget(load_profile_btn)
        profile_actions.addWidget(delete_profile_btn)
        lower_form.addRow("Profile library", profile_actions)

        lower_actions = QHBoxLayout()
        self.lower_show_btn = QPushButton("SHOW LOWER THIRD")
        self.lower_show_btn.setObjectName("primary")
        self.lower_show_btn.clicked.connect(lambda: self.lower_enabled.setChecked(True))
        self.lower_hide_btn = QPushButton("HIDE")
        self.lower_hide_btn.clicked.connect(lambda: self.lower_enabled.setChecked(False))
        lower_actions.addWidget(self.lower_show_btn)
        lower_actions.addWidget(self.lower_hide_btn)
        lower_form.addRow("Quick control", lower_actions)
        design.addWidget(lower_box)
        design.addStretch()
        design_scroll = QScrollArea()
        design_scroll.setWidgetResizable(True)
        design_scroll.setFrameShape(QScrollArea.NoFrame)
        design_scroll.setWidget(design_box)
        body.addWidget(design_scroll, 4)
        layout.addLayout(body, 1)

        preview = QGroupBox("LIVE STYLE PREVIEW")
        pl = QVBoxLayout(preview)
        self.preview_bar = QLabel("LATEST NEWS     ◆     Welcome to REDBOX studio     ◆     Your next headline here")
        self.preview_bar.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.preview_bar.setMinimumHeight(90)
        self.preview_bar.setContentsMargins(18, 8, 18, 8)
        pl.addWidget(self.preview_bar)
        self.url_label = QLabel("Overlay URL: " + self.server.url)
        self.url_label.setObjectName("muted")
        pl.addWidget(self.url_label)
        actions = QHBoxLayout()
        self.add_obs_btn = QPushButton("ADD TICKER TO OBS SCENE")
        self.add_obs_btn.setObjectName("primary")
        self.add_obs_btn.clicked.connect(self.add_to_obs)
        copy_btn = QPushButton("COPY OVERLAY URL")
        copy_btn.clicked.connect(self.copy_url)
        actions.addWidget(self.add_obs_btn)
        actions.addWidget(copy_btn)
        pl.addLayout(actions)
        layout.addWidget(preview)

        # This window owns ticker playback and branding. Keep the advanced
        # graphics window focused on lower-thirds and other non-ticker graphics.
        conn.hide()
        headlines_box.hide()
        preview.hide()
        speed_row_label = form.labelForField(speed_row)
        if speed_row_label:
            speed_row_label.hide()
        self.speed_label.hide()
        for field in (
            self.preset, self.label_text, self.font_family, self.font_size,
            self.bold_text, self.direction, self.speed, self.height,
            self.logo_position, self.logo_separator, self.separator_logo_size,
            self.lower_text_direction, self.number_style,
        ):
            label = form.labelForField(field)
            if label:
                label.hide()
            field.hide()
        # Text direction and numeral style are shared typography options for
        # lower-thirds, so move them into that editor before hiding ticker design.
        lower_form.addRow("Text direction", self.lower_text_direction)
        lower_form.addRow("Digit display", self.number_style)
        self.lower_text_direction.show()
        self.number_style.show()
        for hidden_layout in (colors_row, logo_row, logo_position_row, separator_size_row):
            for index in range(hidden_layout.count()):
                child = hidden_layout.itemAt(index).widget()
                if child:
                    child.hide()
        for widget in (self.logo_label, status_box, breaking_box, status_hint):
            widget.hide()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(500)
        self.refresh_timer.timeout.connect(self.update_preview)
        self.refresh_timer.start()
        self.update_color_buttons()
        if not self._restore_settings():
            self.apply_preset("Breaking News")
        self.on_status_mode_changed()
        self.publish_state()

    def _restore_settings(self):
        if not self.settings.value("ticker/initialized", False, type=bool):
            return False

        def restore_combo(combo, key):
            value = self.settings.value(key, None)
            if value is not None:
                index = combo.findData(value)
                if index < 0:
                    index = combo.findText(str(value))
                if index >= 0:
                    combo.setCurrentIndex(index)

        saved_headlines = self.settings.value("ticker/headlines", [])
        if isinstance(saved_headlines, str):
            saved_headlines = [saved_headlines]
        self.headlines.clear()
        for headline in saved_headlines or []:
            self.headlines.addItem(str(headline))

        self.preset.setCurrentText(self.settings.value("ticker/preset", "Breaking News"))
        for key in self.colors:
            self.colors[key] = self.settings.value("ticker/color_" + key, self.colors[key])
        self.label_text.setText(self.settings.value("ticker/label_text", self.label_text.text()))
        self.font_family.setCurrentFont(QFont(self.settings.value("ticker/font_family", self.font_family.currentFont().family())))
        for widget, key in (
            (self.font_size, "font_size"), (self.height, "height"),
            (self.speed, "speed"), (self.separator_logo_size, "separator_logo_size"),
            (self.status_box_size, "status_image_height"),
        ):
            widget.setValue(int(self.settings.value("ticker/" + key, widget.value())))
        restore_combo(self.direction, "ticker/direction")
        restore_combo(self.lower_text_direction, "ticker/lower_text_direction")
        restore_combo(self.number_style, "ticker/number_style")
        restore_combo(self.logo_position, "ticker/logo_position")
        restore_combo(self.status_value, "ticker/status_value")
        restore_combo(self.status_mode, "ticker/status_mode")
        self.lower_enabled.setChecked(self.settings.value("lower_third/enabled", False, type=bool))
        self.lower_name.setText(self.settings.value("lower_third/name", ""))
        self.lower_title.setText(self.settings.value("lower_third/title", ""))
        self.lower_kicker.setText(self.settings.value("lower_third/kicker", ""))
        self.lower_portrait_path = self.settings.value("lower_third/portrait_path", None) or None
        if self.lower_portrait_path and not os.path.isfile(self.lower_portrait_path):
            self.lower_portrait_path = None
        self.lower_portrait_label.setText(os.path.basename(self.lower_portrait_path) if self.lower_portrait_path else "No portrait selected")
        restore_combo(self.lower_position, "lower_third/position")
        restore_combo(self.lower_template, "lower_third/template")
        restore_combo(self.lower_animation, "lower_third/animation")
        self._restore_lower_profiles()
        self.bold_text.setChecked(self.settings.value("ticker/bold", True, type=bool))
        self.logo_separator.setChecked(self.settings.value("ticker/logo_separator", False, type=bool))
        self.status_text.setText(self.settings.value("ticker/status_text", self.status_value.currentData()))
        self.host.setText(self.settings.value("obs/host", self.host.text()))
        self.port.setText(self.settings.value("obs/port", self.port.text()))

        self.logo_path = self.settings.value("ticker/logo_path", None) or None
        self.status_image_path = self.settings.value("ticker/status_image_path", None) or None
        self.breaking_sound_path = self.settings.value("ticker/breaking_sound_path", None) or None
        self.breaking_text.setText(self.settings.value("ticker/breaking_text", ""))
        self.breaking_sound_enabled.setChecked(self.settings.value("ticker/breaking_sound_enabled", True, type=bool))
        self.breaking_active = False
        if self.breaking_sound_path and not os.path.isfile(self.breaking_sound_path):
            self.breaking_sound_path = None
        self.breaking_sound_label.setText(os.path.basename(self.breaking_sound_path) if self.breaking_sound_path else "No alert sound selected")
        if self.logo_path and not os.path.isfile(self.logo_path):
            self.logo_path = None
        if self.status_image_path and not os.path.isfile(self.status_image_path):
            self.status_image_path = None
        self.logo_label.setText(os.path.basename(self.logo_path) if self.logo_path else "No channel logo selected (transparent PNG recommended)")
        self.status_image_label.setText(os.path.basename(self.status_image_path) if self.status_image_path else "No status image selected")
        self.update_color_buttons()
        return True

    def _save_settings(self):
        self.settings.setValue("ticker/initialized", True)
        self.settings.setValue("ticker/headlines", self.current_headlines())
        self.settings.setValue("ticker/preset", self.preset.currentText())
        self.settings.setValue("ticker/label_text", self.label_text.text())
        self.settings.setValue("ticker/font_family", self.font_family.currentFont().family())
        self.settings.setValue("ticker/font_size", self.font_size.value())
        self.settings.setValue("ticker/height", self.height.value())
        self.settings.setValue("ticker/speed", self.speed.value())
        self.settings.setValue("ticker/direction", self.direction.currentData())
        self.settings.setValue("ticker/lower_text_direction", self.lower_text_direction.currentData())
        self.settings.setValue("ticker/number_style", self.number_style.currentData())
        self.settings.setValue("ticker/bold", self.bold_text.isChecked())
        self.settings.setValue("ticker/logo_path", self.logo_path or "")
        self.settings.setValue("ticker/logo_position", self.logo_position.currentData())
        self.settings.setValue("ticker/logo_separator", self.logo_separator.isChecked())
        self.settings.setValue("ticker/separator_logo_size", self.separator_logo_size.value())
        self.settings.setValue("ticker/status_value", self.status_value.currentData())
        self.settings.setValue("ticker/status_text", self.status_text.text())
        self.settings.setValue("ticker/status_mode", self.status_mode.currentData())
        self.settings.setValue("ticker/status_image_path", self.status_image_path or "")
        self.settings.setValue("ticker/status_image_height", self.status_box_size.value())
        self.settings.setValue("ticker/breaking_text", self.breaking_text.text())
        self.settings.setValue("ticker/breaking_sound_path", self.breaking_sound_path or "")
        self.settings.setValue("ticker/breaking_sound_enabled", self.breaking_sound_enabled.isChecked())
        self.settings.setValue("lower_third/enabled", self.lower_enabled.isChecked())
        self.settings.setValue("lower_third/name", self.lower_name.text())
        self.settings.setValue("lower_third/title", self.lower_title.text())
        self.settings.setValue("lower_third/kicker", self.lower_kicker.text())
        self.settings.setValue("lower_third/portrait_path", self.lower_portrait_path or "")
        self.settings.setValue("lower_third/position", self.lower_position.currentData())
        self.settings.setValue("lower_third/template", self.lower_template.currentData())
        self.settings.setValue("lower_third/animation", self.lower_animation.currentData())
        for key, value in self.colors.items():
            self.settings.setValue("ticker/color_" + key, value)
        self.settings.setValue("obs/host", self.host.text())
        self.settings.setValue("obs/port", self.port.text())
        self.settings.sync()

    def on_status_preset_changed(self, *_):
        if hasattr(self, "status_text"):
            self.status_text.setText(self.status_value.currentData() or "LIVE")
        self.publish_state()

    def choose_breaking_sound(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select breaking-news alert sound", "",
            "Audio files (*.wav *.mp3 *.ogg *.m4a);;All files (*.*)"
        )
        if path:
            self.breaking_sound_path = path
            self.breaking_sound_label.setText(os.path.basename(path))
            self.publish_state()

    def clear_breaking_sound(self):
        self.breaking_sound_path = None
        self.breaking_sound_label.setText("No alert sound selected")
        self.publish_state()

    def start_breaking_news(self):
        if not self.breaking_text.text().strip():
            QMessageBox.information(self, "Breaking news", "Enter the breaking-news headline first.")
            return
        self.breaking_active = True
        self.breaking_status.setText("STATUS: BREAKING NEWS ON AIR — awaiting operator command")
        self.breaking_status.setStyleSheet("color:#ff626c;font-weight:800")
        self.publish_state()

    def end_breaking_news(self):
        self.breaking_active = False
        self.breaking_status.setText("STATUS: NORMAL TICKER")
        self.breaking_status.setStyleSheet("color:#9ba1ac")
        self.publish_state()
    def current_headlines(self):
        return [self.headlines.item(i).text() for i in range(self.headlines.count())]

    def publish_state(self, *_):
        if not hasattr(self, "direction"):
            return
        self.server.update(
            headlines=self.current_headlines(),
            speed=self.speed.value(),
            direction=self.direction.currentData(),
            lower_third_text_direction=self.lower_text_direction.currentData(),
            number_style=self.number_style.currentData(),
            logo=self.logo_path,
            height=self.height.value(),
            background=self.colors["background"],
            accent=self.colors["accent"],
            text_color=self.colors["text_color"],
            label_text=self.label_text.text().strip(),
            font_family=self.font_family.currentFont().family(),
            font_size=self.font_size.value(),
            bold=self.bold_text.isChecked(),
            logo_separator=self.logo_separator.isChecked(),
            separator_logo_size=self.separator_logo_size.value(),
            logo_position=self.logo_position.currentData(),
            status_value=self.status_value.currentData(),
            status_text=self.status_text.text().strip(),
            status_mode=self.status_mode.currentData(),
            status_image=self.status_image_path,
            status_image_height=self.status_box_size.value(),
            breaking_news_active=self.breaking_active,
            breaking_news_text=self.breaking_text.text().strip(),
            breaking_sound=self.breaking_sound_path,
            breaking_sound_enabled=self.breaking_sound_enabled.isChecked(),
            lower_third_enabled=self.lower_enabled.isChecked(),
            lower_third_name=self.lower_name.text().strip(),
            lower_third_title=self.lower_title.text().strip(),
            lower_third_kicker=self.lower_kicker.text().strip(),
            lower_third_portrait=self.lower_portrait_path,
            lower_third_position=self.lower_position.currentData(),
            lower_third_template=self.lower_template.currentData(),
            lower_third_animation=self.lower_animation.currentData(),
        )
        self._save_settings()
        self.update_preview()

    def update_preview(self):
        items = self.current_headlines()
        separator_preview = "   [CHANNEL LOGO]   " if self.logo_separator.isChecked() and self.logo_path else "   ◆   "
        sample = separator_preview.join(items) if items else "Add a headline to begin"
        label = self.label_text.text().strip()
        self.preview_bar.setText((label + "     ◆     " if label else "") + sample)
        self.preview_bar.setStyleSheet(
            "background:%s;color:%s;border-top:4px solid %s;border-radius:4px;"
            "font-family:'%s';font-size:%dpx;font-weight:%s;"
            % (self.colors["background"], self.colors["text_color"], self.colors["accent"],
               self.font_family.currentFont().family().replace("'", ""), self.font_size.value(),
               "700" if self.bold_text.isChecked() else "400")
        )

    def update_color_buttons(self):
        for key, button in self.color_buttons.items():
            color = self.colors[key]
            button.setStyleSheet(
                "QPushButton{background:%s;color:%s;border:1px solid #777;border-radius:5px;padding:9px;}"
                % (color, "#ffffff" if key != "background" or color.lower() != "#f1f2f4" else "#111111")
            )

    def choose_color(self, key):
        color = QColorDialog.getColor(QColor(self.colors[key]), self, "Choose " + key.replace("_", " "))
        if color.isValid():
            self.colors[key] = color.name()
            self.update_color_buttons()
            self.publish_state()

    def apply_preset(self, name):
        preset = PRESETS.get(name)
        if not preset:
            return
        for key in self.colors:
            self.colors[key] = preset[key]
        self.label_text.setText(preset["label_text"])
        self.update_color_buttons()
        self.publish_state()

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
        path, _ = QFileDialog.getOpenFileName(
            self, "Select channel logo", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self.logo_path = path
            self.logo_label.setText(path.rsplit("/", 1)[-1].rsplit(chr(92), 1)[-1])
            self.publish_state()

    def clear_logo(self):
        self.logo_path = None
        self.logo_label.setText("No channel logo selected (transparent PNG recommended)")
        self.publish_state()

    def on_status_mode_changed(self, *_):
        image_mode = self.status_mode.currentData() == "image"
        self.status_text.setEnabled(not image_mode)
        self.choose_status_image_btn.setEnabled(image_mode)
        self.clear_status_image_btn.setEnabled(image_mode)
        self.status_box_size.setEnabled(image_mode)
        self.publish_state()

    def choose_status_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select LIVE / REPLAY / RECORDED graphic", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp *.gif)"
        )
        if path:
            self.status_image_path = path
            self.status_image_label.setText(path.rsplit("/", 1)[-1].rsplit(chr(92), 1)[-1])
            self.status_mode.setCurrentIndex(self.status_mode.findData("image"))
            self.publish_state()

    def clear_status_image(self):
        self.status_image_path = None
        self.status_image_label.setText("No status image selected")
        self.status_mode.setCurrentIndex(self.status_mode.findData("text"))
        self.publish_state()

    def _restore_lower_profiles(self):
        raw = self.settings.value("lower_third/profiles", "{}")
        try:
            profiles = json.loads(raw) if isinstance(raw, str) else dict(raw or {})
        except (TypeError, ValueError):
            profiles = {}
        self.lower_profiles = profiles if isinstance(profiles, dict) else {}
        self.lower_preset_combo.blockSignals(True)
        self.lower_preset_combo.clear()
        self.lower_preset_combo.addItem("Select saved profile…", "")
        for name in sorted(self.lower_profiles, key=str.casefold):
            self.lower_preset_combo.addItem(name, name)
        self.lower_preset_combo.setCurrentIndex(0)
        self.lower_preset_combo.blockSignals(False)

    def _save_lower_profiles(self):
        self.settings.setValue("lower_third/profiles", json.dumps(self.lower_profiles, ensure_ascii=False))
        self.settings.sync()

    def _current_lower_profile(self):
        return {
            "name": self.lower_name.text().strip(),
            "title": self.lower_title.text().strip(),
            "kicker": self.lower_kicker.text().strip(),
            "portrait_path": self.lower_portrait_path or "",
            "position": self.lower_position.currentData() or "bottom-left",
            "template": self.lower_template.currentData() or "guest",
            "animation": self.lower_animation.currentData() or "slide",
        }

    def save_lower_profile(self):
        name, ok = QInputDialog.getText(self, "Save lower-third profile", "Profile name:")
        name = name.strip()
        if not ok or not name:
            return
        self.lower_profiles[name] = self._current_lower_profile()
        self._save_lower_profiles()
        self._restore_lower_profiles()
        index = self.lower_preset_combo.findData(name)
        if index >= 0:
            self.lower_preset_combo.setCurrentIndex(index)
        QMessageBox.information(self, "Profile saved", f'"{name}" was saved to the lower-third profile library.')

    def load_selected_lower_profile(self):
        name = self.lower_preset_combo.currentData()
        if name:
            self.load_lower_profile(self.lower_preset_combo.currentIndex())

    def load_lower_profile(self, index):
        name = self.lower_preset_combo.itemData(index)
        profile = self.lower_profiles.get(name) if name else None
        if not isinstance(profile, dict):
            return
        self.lower_name.setText(str(profile.get("name", "")))
        self.lower_title.setText(str(profile.get("title", "")))
        self.lower_kicker.setText(str(profile.get("kicker", "")))
        portrait = profile.get("portrait_path") or ""
        self.lower_portrait_path = portrait if portrait and os.path.isfile(portrait) else None
        self.lower_portrait_label.setText(os.path.basename(self.lower_portrait_path) if self.lower_portrait_path else "No portrait selected")
        position = self.lower_position.findData(profile.get("position", "bottom-left"))
        self.lower_position.setCurrentIndex(position if position >= 0 else 0)
        template = self.lower_template.findData(profile.get("template", "guest"))
        self.lower_template.setCurrentIndex(template if template >= 0 else 0)
        animation = self.lower_animation.findData(profile.get("animation", "slide"))
        self.lower_animation.setCurrentIndex(animation if animation >= 0 else 0)
        self.publish_state()

    def delete_lower_profile(self):
        name = self.lower_preset_combo.currentData()
        if not name or name not in self.lower_profiles:
            QMessageBox.information(self, "Select a profile", "Choose a saved profile to delete.")
            return
        answer = QMessageBox.question(
            self, "Delete lower-third profile",
            f'Delete the saved profile "{name}"?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return
        del self.lower_profiles[name]
        self._save_lower_profiles()
        self._restore_lower_profiles()

    def choose_lower_portrait(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select lower-third portrait", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self.lower_portrait_path = path
            self.lower_portrait_label.setText(os.path.basename(path))
            self.publish_state()

    def clear_lower_portrait(self):
        self.lower_portrait_path = None
        self.lower_portrait_label.setText("No portrait selected")
        self.publish_state()

    def connect_obs(self):
        try:
            self.obs.connect(self.host.text().strip(), int(self.port.text().strip()), self.password.text())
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
        # This is a secondary editor window. Closing it must not stop the
        # shared overlay server used by the dedicated ticker control window.
        self._save_settings()
        self.hide()
        event.ignore()
