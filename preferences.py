"""Editable, host-local dialogue playlist and display preferences."""
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QDialogButtonBox,QFileDialog,
    QFormLayout,QHBoxLayout,QLabel,QPushButton,QSpinBox,QTableWidget,QTableWidgetItem,
    QVBoxLayout,QAbstractItemView,QHeaderView,QMessageBox,QSystemTrayIcon)

MEDIA=Path(__file__).resolve().parent/"media"


def default_lines():
    return [{"text":c["text"],"gif":c["id"]+".gif","wav":c["id"]+".wav"}
            for c in json.loads((MEDIA/"reactions.json").read_text("utf-8"))]


def playlist(prefs):
    try:
        rows=json.loads(prefs.value("playlist","[]"))
        if rows and all(isinstance(r,dict) and all(isinstance(r.get(k),str) and r[k] for k in ("text","gif","wav")) for r in rows):
            return rows
    except (ValueError,TypeError):
        pass
    return default_lines()


class PlaylistEditor(QDialog):
    def __init__(self,panel):
        super().__init__(panel)
        self.pet=panel.pet
        self.panel=panel
        pet=self.pet
        self.setWindowTitle(pet.host+" · 碰杯台词")
        self.resize(560,480)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("碰杯台词　·　双击改字，选中一行可试听或更换素材"))
        self.table=QTableWidget(0,3)
        self.table.setHorizontalHeaderLabels(["台词","动作 GIF","语音 WAV"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(1,96)
        self.table.setColumnWidth(2,96)
        layout.addWidget(self.table)
        self.load(panel.lines)
        for group in [[("新增",self.add),("删除",self.remove),("上移",lambda:self.move_row(-1)),("下移",lambda:self.move_row(1))],
                      [("换动作",lambda:self.choose(1)),("换语音",lambda:self.choose(2)),("试听",self.preview),("恢复默认",self.defaults)]]:
            bar=QHBoxLayout()
            layout.addLayout(bar)
            for label,callback in group:
                button=QPushButton(label)
                button.clicked.connect(callback)
                bar.addWidget(button)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def load(self,rows):
        self.table.setRowCount(0)
        for row in rows:
            self.insert(row)
        self.table.selectRow(0)

    def insert(self,line):
        i=self.table.rowCount()
        self.table.insertRow(i)
        self.table.setItem(i,0,QTableWidgetItem(line["text"]))
        for col,key in [(1,"gif"),(2,"wav")]:
            item=QTableWidgetItem(Path(line[key]).name)
            item.setData(Qt.ItemDataRole.UserRole,line[key])
            item.setToolTip(line[key])
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i,col,item)
        self.table.selectRow(i)

    def values(self):
        return [{"text":self.table.item(i,0).text().strip(),
                 "gif":self.table.item(i,1).data(Qt.ItemDataRole.UserRole),
                 "wav":self.table.item(i,2).data(Qt.ItemDataRole.UserRole)} for i in range(self.table.rowCount())]

    def add(self):
        self.insert(dict(default_lines()[0],text="新台词"))
        self.table.editItem(self.table.item(self.table.currentRow(),0))

    def remove(self):
        if self.table.rowCount()>1 and self.table.currentRow()>=0:
            self.table.removeRow(self.table.currentRow())

    def move_row(self,delta):
        i=self.table.currentRow()
        j=i+delta
        if i>=0 and 0<=j<self.table.rowCount():
            rows=self.values()
            rows[i],rows[j]=rows[j],rows[i]
            self.load(rows)
            self.table.selectRow(j)

    def choose(self,col):
        i=self.table.currentRow()
        if i<0:return
        path,_=QFileDialog.getOpenFileName(self,"选择本地素材","", "动画 (*.gif)" if col==1 else "语音 (*.wav)")
        if path:
            item=self.table.item(i,col)
            item.setText(Path(path).name)
            item.setData(Qt.ItemDataRole.UserRole,path)
            item.setToolTip(path)

    def preview(self):
        i=self.table.currentRow()
        if i>=0:
            self.pet.play_voice(self.values()[i]["wav"],self.panel.controls["volume"].value())

    def defaults(self):
        self.load(default_lines())
    def accept(self):
        import wave
        for idx,row in enumerate(self.values()):
            try:
                if not row["text"] or len(row["text"])>180 or not QImageReader(str(MEDIA/row["gif"])).canRead():
                    raise ValueError()
                with wave.open(str(MEDIA/row["wav"])) as wav:
                    if not wav.getnframes(): raise ValueError()
            except (OSError,ValueError,wave.Error,EOFError):
                self.table.selectRow(idx)
                QMessageBox.information(self,"请检查台词",f"第 {idx+1} 行需要 1–180 字的台词、可读取的 GIF 和 PCM WAV。")
                return
        super().accept()

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QGridLayout, QSlider, QButtonGroup, QFrame
from wine_list import font

PANEL_STYLE = """
QDialog {background: #251c30; color:#f9e9ef}
QFrame#paper {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #38273f,stop:1 #211927);
 border:1px solid #c084a2;border-radius:14px}
QLabel,QCheckBox {color:#f2dfe8; background:transparent}
QLabel#dim {color:#d9bacb} QLabel#value {color:#ffb0d2}
QSlider::groove:horizontal {height:5px; background:#4e374e;border-radius:2px}
QSlider::sub-page:horizontal {background:#df729f;border-radius:2px}
QSlider::handle:horizontal {background:#fc95bc;border:2px solid #ffe2ed;width:13px;margin:-6px 0;border-radius:8px}
QPushButton {color:#f6e3ec;background:#483045;border:1px solid #73506a;border-radius:6px;padding:5px 9px}
QPushButton:hover {background:#604155} QPushButton:focus {border:1px solid #ffb5d5}
QPushButton:checked,QPushButton#primary {background:#873658;border-color:#c56a94;color:white}
QCheckBox {spacing:6px} QCheckBox::indicator {width:14px;height:14px;border-radius:4px;border:1px solid #a77c96;background:#3b2b40}
QCheckBox::indicator:checked {background:#e784ac;image:none;border:4px solid #ffbed8;width:8px;height:8px}
QTableWidget {background:#fff5f8;color:#352838;gridline-color:#d5b5c5}
"""


class Preferences(QDialog):
    def __init__(self, pet):
        super().__init__(pet, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.pet = pet
        self.lines = pet.lines
        self.action = ""
        self.controls = {}
        self.setWindowTitle("梵·醺儿 · 挂件设置")
        self.setFont(font("sans", 14))
        self.setStyleSheet(PANEL_STYLE)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        frame = QFrame(objectName="paper")
        outer.addWidget(frame)
        body = QVBoxLayout(frame)
        body.setContentsMargins(19,14,19,15)
        body.setSpacing(9)
        head = QHBoxLayout()
        portrait = QLabel()
        portrait.setPixmap(QPixmap(str(MEDIA/"idle.png")).scaled(44,47,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        head.addWidget(portrait)
        title = QLabel("梵·醺儿")
        title.setFont(font("serif",20))
        head.addWidget(title)
        head.addStretch()
        head.addWidget(QLabel(pet.host+" 酒吧", objectName="dim"))
        body.addLayout(head)
        grid = QGridLayout()
        grid.setSpacing(9)
        body.addLayout(grid)
        sliders = [
            ("size","挂件大小",65,150,100,"%"),
            ("opacity","透明度",30,100,100,"%"),
            ("cardSize","气泡大小",70,130,100,"%"),
            ("snapEdge","边缘吸附",0,40,0," px"),
            ("volume","语音音量",0,100,75,"%"),
            ("delay","酒杯停留",0,120,12," 秒"),
        ]
        for i,(key,label,lo,hi,default,unit) in enumerate(sliders):
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setAccessibleName(label)
            slider.setRange(lo,hi)
            reading = QLabel(objectName="value")
            reading.setMinimumWidth(54)
            reading.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            def read(n, output=reading, suffix=unit, setting=key):
                output.setText("常驻" if setting=="delay" and not n else f"{n}{suffix}")
            slider.valueChanged.connect(read)
            slider.setValue(pet.prefs.value(key,default,type=int))
            read(slider.value())
            grid.addWidget(QLabel(label),i,0)
            grid.addWidget(slider,i,1)
            grid.addWidget(reading,i,2)
            self.controls[key] = slider
        grid.setColumnStretch(1,1)
        toggles = QGridLayout()
        body.addLayout(toggles)
        self.toggles = {}
        for i,(key,label,default) in enumerate((
                ("contextMotion","上下文联动",True),("mute","语音静音",False),
                ("idleHops","待机彩蛋",True),("randomReactions","随机碰杯",True))):
            check = QCheckBox(label)
            check.setChecked(pet.prefs.value(key,default,type=bool))
            toggles.addWidget(check,i//2,i%2)
            self.toggles[key] = check
        mirror = QHBoxLayout()
        mirror.addWidget(QLabel("角色镜像"))
        self.mirrors = QButtonGroup(self)
        for i,label in enumerate(("自动","总是","从不")):
            button = QPushButton(label,checkable=True)
            self.mirrors.addButton(button,i)
            button.setChecked(i==pet.prefs.value("mirror",0,type=int))
            mirror.addWidget(button)
        body.addLayout(mirror)
        editor = QPushButton("碰杯台词与素材…")
        editor.clicked.connect(self.edit_lines)
        body.addWidget(editor)
        hide = QPushButton("隐藏挂件")
        hide.setEnabled(QSystemTrayIcon.isSystemTrayAvailable())
        hide.setToolTip("隐藏后，可在系统托盘菜单中选择「显示挂件」。")
        hide.clicked.connect(lambda: self.finish("hide"))
        body.addWidget(hide)
        bar = QHBoxLayout()
        body.addLayout(bar)
        for key,label in (("quota","报账"),("reset","归位"),("","完成")):
            button = QPushButton(label)
            button.setDefault(not key)
            if not key:
                button.setObjectName("primary")
            button.clicked.connect(lambda checked=False, action=key: self.finish(action))
            bar.addWidget(button)
        notice = QLabel('<a style="color:#d9bacb" href="https://github.com/blueroaring/femme-soule-quota/blob/main/FAN-WORK-NOTICE.md">《酒鬼女神的酒诡》非官方二次创作 · 权利声明</a>')
        notice.setOpenExternalLinks(True)
        notice.setFont(font("sans",11))
        body.addWidget(notice)
        self.setMinimumWidth(326)

    def edit_lines(self):
        editor = PlaylistEditor(self)
        if editor.exec() == QDialog.DialogCode.Accepted:
            self.lines = editor.values()
        self.pet.stop_voice()
        editor.deleteLater()

    def finish(self, action):
        self.action = action
        for key, slider in self.controls.items():
            self.pet.prefs.setValue(key,slider.value())
        for key, check in self.toggles.items():
            self.pet.prefs.setValue(key,check.isChecked())
        self.pet.prefs.setValue("mirror",self.mirrors.checkedId())
        self.pet.prefs.setValue("playlist",json.dumps(self.lines,ensure_ascii=False))
        self.accept()
