"""Editable, host-local dialogue playlist and display preferences."""
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QDialogButtonBox,QFileDialog,
    QFormLayout,QHBoxLayout,QLabel,QPushButton,QSpinBox,QTableWidget,QTableWidgetItem,
    QVBoxLayout,QAbstractItemView,QHeaderView,QMessageBox)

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


class Preferences(QDialog):
    def __init__(self,pet):
        super().__init__(pet)
        self.pet=pet
        self.setWindowTitle(pet.host+" · 梵·醺儿设置")
        self.resize(560,480)
        layout=QVBoxLayout(self)
        form=QFormLayout()
        layout.addLayout(form)
        self.volume=self.number(form,"语音音量",0,100,pet.volume,"%")
        self.size=self.number(form,"挂件大小",65,150,round(pet.preferred_scale*100),"%")
        self.delay=self.number(form,"酒杯停留",0,120,pet.delay," 秒")
        self.delay.setSpecialValueText("保持展开")
        self.shuffle=QCheckBox("每轮打乱台词顺序")
        self.shuffle.setChecked(pet.shuffle)
        form.addRow(self.shuffle)
        self.hops=QCheckBox("待机时偶尔触发 Q 版彩蛋")
        self.hops.setChecked(pet.idle_hops)
        form.addRow(self.hops)
        layout.addWidget(QLabel("碰杯台词　·　双击改字，选中一行可试听或更换素材"))
        self.table=QTableWidget(0,3)
        self.table.setHorizontalHeaderLabels(["台词","动作 GIF","语音 WAV"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(1,96)
        self.table.setColumnWidth(2,96)
        layout.addWidget(self.table)
        self.load(pet.lines)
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

    def number(self,form,label,low,high,value,unit):
        box=QSpinBox()
        box.setRange(low,high)
        box.setSuffix(unit)
        box.setValue(value)
        form.addRow(label,box)
        return box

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
            self.pet.play_voice(self.values()[i]["wav"],self.volume.value())

    def defaults(self):
        self.load(default_lines())
        self.volume.setValue(75)
        self.size.setValue(100)
        self.delay.setValue(12)
        self.shuffle.setChecked(True)
        self.hops.setChecked(True)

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
