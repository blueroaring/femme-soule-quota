"""万魔殿酒单 — Femme Soule desktop quota widget."""
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
import time
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal, QObject, QPoint, QRectF, QPointF, QSettings
from PySide6.QtGui import QColor, QFont, QIcon, QMovie, QPainter, QPainterPath, QPen, QPixmap, QLinearGradient
from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QFileDialog, QMessageBox,
                               QDialog, QVBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton)

from quota import Row, Unavailable, codex_quota, antigravity_quota
from nebula import configured_quota

ART = Path(__file__).parent/"assets/femme.png"
W, H = 284, 320
INK = "#251b2b"
ROSE = "#efa3b5"
PAPER = "#fff1e0"
GOLD = "#efc489"
LINES = [
    ["亲爱的，这一杯，陪我慢慢喝。", "还早呢。杯沿都没碰热。", "你的位子，我一直留着。"],
    ["亲爱的，杯里的月亮在晃。", "怎么有两位甜心？都坐下。", "再对一杯，我就告诉你秘密。"],
    ["亲爱的……扶一下我的角。", "杯底到了？再陪我坐一会儿。", "别走嘛。等下一轮，一起喝。"],
]


def query(provider):
    if provider == "Antigravity":
        return antigravity_quota()
    try:
        return codex_quota()
    except Unavailable as error:
        result = configured_quota()
        if result is not None:
            return result
        raise error


def reset_label(row):
    if not row or not row.reset:
        return ""
    return datetime.fromtimestamp(row.reset).strftime("%m/%d %H:%M") + " 重置"


class Events(QObject):
    finished = Signal(str, object, str)


class Pet(QWidget):
    def __init__(self, settings=None, start=True):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("万魔殿酒单 · 梵·醺儿")
        self.prefs = settings if settings is not None else QSettings("FemmeSoule", "QuotaPet")
        self.provider = self.prefs.value("provider", "Codex")
        if self.provider not in ("Codex","Antigravity"):
            self.provider = "Codex"
        if self.prefs.value("binary"):
            os.environ["FEMME_CODEX_BIN"] = self.prefs.value("binary")
        self.scale_factor = self.prefs.value("scale",1.0,type=float)
        self.resize(round(W*self.scale_factor),round(H*self.scale_factor))
        self.snap = None
        self.error = ""
        self.busy = set()
        self.bubble = ""
        self.last_level = None
        self.movie = None
        self.art = QPixmap(str(ART))
        self.load_art()
        self.sound_proc = None
        self.details = None
        self.events = Events(self)
        self.events.finished.connect(self.result)
        self.clock = time.monotonic()
        self.press = None
        self.dragged = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(80)
        self.hide_bubble = QTimer(self,singleShot=True)
        self.hide_bubble.timeout.connect(self.clear_bubble)
        self.poll = QTimer(self,interval=120000)
        self.poll.timeout.connect(self.refresh)
        self.place()
        self.setToolTip("点梵·醺儿碰杯，点酒单查看额度。拖动移动，右键打开菜单。")
        self.setAccessibleName(self.windowTitle())
        if start:
            self.poll.start()
            QTimer.singleShot(0,self.refresh)

    def place(self):
        area = QApplication.primaryScreen().availableGeometry()
        saved = self.prefs.value("position")
        if isinstance(saved,QPoint) and any(s.availableGeometry().contains(saved+QPoint(self.width()//2,self.height()//2)) for s in QApplication.screens()):
            self.move(saved)
        else:
            self.move(area.right()-self.width()-24,area.bottom()-self.height()-24)

    def load_art(self):
        if self.movie:
            self.movie.stop()
            self.movie.deleteLater()
            self.movie = None
        path = self.prefs.value("gif","")
        if path and Path(path).is_file():
            movie = QMovie(path,parent=self)
            if movie.isValid():
                movie.frameChanged.connect(self.update)
                self.movie = movie
                movie.start()
            else:
                movie.deleteLater()

    def refresh(self):
        provider = self.provider
        if provider in self.busy:
            return
        self.busy.add(provider)
        self.update()
        def worker():
            try:
                snap, error = query(provider), ""
            except Unavailable as exc:
                snap, error = None, str(exc)
            except Exception:
                snap, error = None, "读取失败，请检查客户端并刷新。"
            self.events.finished.emit(provider,snap,error)
        threading.Thread(target=worker,daemon=True).start()

    def result(self,provider,snap,error):
        self.busy.discard(provider)
        if provider != self.provider:
            return
        self.snap, self.error = snap, error
        level = self.level()
        if self.last_level is not None and level == 2 and self.last_level != 2:
            self.say("亲爱的，这杯只剩最后几口了。")
        self.last_level = level if snap else None
        self.update()
        if self.details and self.details.isVisible():
            self.fill_details()

    def switch(self,provider):
        if provider != self.provider:
            self.provider = provider
            self.prefs.setValue("provider",provider)
            self.snap, self.error, self.last_level = None, "", None
            self.clear_bubble()
        self.refresh()
        self.update()

    def row(self):
        if not self.snap or not self.snap.rows:
            return None
        key = self.prefs.value("selected/"+self.provider)
        return next((r for r in self.snap.rows if r.key==key),self.snap.rows[0])

    def level(self):
        r = self.row()
        if not r or r.percent is None:
            return 0
        return 2 if r.percent<=20 else 1 if r.percent<=55 else 0

    def clear_bubble(self):
        self.bubble = ""
        self.update()

    def say(self,text):
        self.bubble = text
        self.hide_bubble.start(4300)
        self.update()

    def cheers(self):
        self.say(random.choice(LINES[self.level()]))
        path = self.prefs.value("voice","")
        if path and Path(path).is_file() and self.prefs.value("sound",True,type=bool):
            try:
                if sys.platform=="win32":
                    import winsound
                    winsound.PlaySound(path,winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
                elif sys.platform=="darwin":
                    if self.sound_proc and self.sound_proc.poll() is None:
                        self.sound_proc.terminate()
                    self.sound_proc = subprocess.Popen(["/usr/bin/afplay",path],stderr=subprocess.DEVNULL)
            except (RuntimeError,OSError):
                self.say("这段语音无法播放，请导入 PCM WAV。")

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.SmoothPixmapTransform)
        p.scale(self.width()/W,self.height()/H)
        p.setPen(Qt.PenStyle.NoPen)
        def box(x,y,w,h,r,color):
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x,y,w,h),r,r)
        def words(x,y,w,h,value,size,color=PAPER,bold=False,align=Qt.AlignmentFlag.AlignLeft):
            font=QFont("Segoe UI" if sys.platform=="win32" else "PingFang SC")
            font.setPixelSize(size)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(color))
            value=p.fontMetrics().elidedText(str(value),Qt.TextElideMode.ElideRight,int(w))
            p.drawText(QRectF(x,y,w,h),align|Qt.AlignmentFlag.AlignVCenter,value)
            p.setPen(Qt.PenStyle.NoPen)
        # Portrait leans more broadly as the selected glass empties.
        level = self.level()
        phase = (time.monotonic()-self.clock)*1.5
        pix = self.movie.currentPixmap() if self.movie else self.art
        if not pix.isNull():
            p.save()
            p.translate(151,209)
            p.rotate(math.sin(phase)*(1.1+level*1.8))
            p.translate(-151,-209)
            ratio = min(226/pix.width(),213/pix.height())
            pw,ph = pix.width()*ratio,pix.height()*ratio
            p.drawPixmap(QRectF(147-pw/2,209-ph+math.sin(phase)*1.5,pw,ph),pix,QRectF(pix.rect()))
            p.restore()
        box(6,196,272,119,20,"#70251a29")
        box(4,191,276,120,20,INK)
        box(6,193,272,116,18,"#443040")
        box(7,194,270,114,17,"#2f2534")
        words(22,200,143,23,"万魔殿酒单",15,GOLD,True)
        words(144,200,92,23,self.provider,12,"#e5cbd2",True,Qt.AlignmentFlag.AlignRight)
        words(244,198,22,25,"⋯",19,ROSE,True)
        r=self.row()
        value=r.display() if r else "—"
        words(22,225,144,40,value,32 if len(value)<8 else 17,PAPER,True)
        words(23,267,197,21,r.label if r else ("额度暂不可用" if self.error else "正在读取额度"),13,"#e6c4d0")
        bottom=reset_label(r) or (r.value if r and r.percent is not None else "")
        if not bottom:
            bottom=("更新于 "+datetime.fromtimestamp(self.snap.timestamp).strftime("%H:%M")) if self.snap else "点酒单查看详情"
        words(23,287,195,16,bottom,10,"#c6a9b6")
        glass = QPainterPath()
        glass.moveTo(220,234)
        glass.lineTo(260,234)
        glass.lineTo(254,276)
        glass.quadTo(240,281,226,276)
        glass.closeSubpath()
        p.setBrush(QColor("#463743"))
        p.drawPath(glass)
        if r and r.percent is not None and r.percent>0:
            p.save()
            p.setClipPath(glass)
            top=278-max(2,44*r.percent/100)
            grad=QLinearGradient(0,top,0,279)
            grad.setColorAt(0,QColor("#f8cf9b"))
            grad.setColorAt(1,QColor("#d66288"))
            p.fillRect(QRectF(220,top,41,279-top),grad)
            p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#ebc6c2"),1.8))
        p.drawPath(glass)
        p.drawLine(QPointF(224,237),QPointF(256,237))
        p.setPen(Qt.PenStyle.NoPen)
        if self.bubble:
            box(5,8,274,33,15,"#fff0de")
            words(13,9,258,31,self.bubble,13,INK,True,Qt.AlignmentFlag.AlignHCenter)
        p.end()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.press=event.globalPosition().toPoint()
            self.origin=self.pos()
            self.dragged=False

    def mouseMoveEvent(self,event):
        if self.press is not None:
            delta=event.globalPosition().toPoint()-self.press
            if delta.manhattanLength()>QApplication.startDragDistance():
                self.dragged=True
            if self.dragged:
                self.move(self.origin+delta)

    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or self.press is None:
            return
        self.press=None
        if self.dragged:
            scr=QApplication.screenAt(event.globalPosition().toPoint()) or self.screen()
            a=scr.availableGeometry()
            x=max(a.left(),min(self.x(),a.right()-self.width()+1))
            y=max(a.top(),min(self.y(),a.bottom()-self.height()+1))
            self.move(x,y)
            self.prefs.setValue("position",self.pos())
        elif event.position().y()*H/self.height()<191:
            self.cheers()
        elif event.position().x()*W/self.width()>236 and event.position().y()*H/self.height()<225:
            self.menu(event.globalPosition().toPoint())
        else:
            self.show_details()

    def contextMenuEvent(self,event):
        self.menu(event.globalPos())

    def choose_file(self,kind):
        title,pattern={"gif":("导入本地动画","GIF (*.gif)"),"voice":("导入碰杯语音","PCM WAV (*.wav)"),
                       "binary":("选择 Codex 可执行文件","程序 (*.exe)" if os.name=="nt" else "所有文件 (*)")}[kind]
        path,_=QFileDialog.getOpenFileName(self,title,"",pattern)
        if path:
            if kind=="gif" and not QMovie(path).isValid():
                QMessageBox.information(self,title,"无法播放这个 GIF。")
                return
            self.prefs.setValue(kind,path)
            if kind=="gif":
                self.load_art()
            if kind=="binary":
                os.environ["FEMME_CODEX_BIN"]=path
                self.refresh()

    def menu(self,pos):
        m=QMenu(self)
        for provider in ("Codex","Antigravity"):
            a=m.addAction(provider)
            a.setCheckable(True)
            a.setChecked(provider==self.provider)
            a.triggered.connect(lambda checked=False,p=provider:self.switch(p))
        m.addSeparator()
        m.addAction("额度明细…",self.show_details)
        m.addAction("立即刷新",self.refresh)
        size=m.addMenu("挂件大小")
        for val in (0.8,1,1.25):
            size.addAction(f"{val:.0%}",lambda v=val:self.set_scale(v))
        media=m.addMenu("角色与语音")
        media.addAction("导入本地 GIF…",lambda:self.choose_file("gif"))
        media.addAction("恢复内置立绘",self.restore_art)
        media.addAction("导入碰杯语音 WAV…",lambda:self.choose_file("voice"))
        sound=media.addAction("播放碰杯语音")
        sound.setCheckable(True)
        sound.setChecked(self.prefs.value("sound",True,type=bool))
        sound.toggled.connect(lambda v:self.prefs.setValue("sound",v))
        m.addAction("指定 Codex 程序…",lambda:self.choose_file("binary"))
        m.addSeparator()
        m.addAction("退出",QApplication.quit)
        m.exec(pos)
        m.deleteLater()

    def restore_art(self):
        self.prefs.remove("gif")
        self.load_art()

    def set_scale(self,val):
        self.prefs.setValue("scale",val)
        self.resize(round(W*val),round(H*val))
        self.place()

    def show_details(self):
        if not self.details:
            d=QDialog(self)
            self.details=d
            d.setMinimumSize(375,270)
            layout=QVBoxLayout(d)
            self.note=QLabel()
            self.note.setWordWrap(True)
            self.note.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.note)
            self.listing=QListWidget()
            self.listing.itemClicked.connect(self.select_row)
            layout.addWidget(self.listing)
            btn=QPushButton("立即刷新")
            btn.clicked.connect(self.refresh)
            layout.addWidget(btn)
        self.fill_details()
        self.details.show()
        self.details.raise_()
        self.details.activateWindow()

    def fill_details(self):
        self.details.setWindowTitle(self.provider+" · 额度明细")
        self.note.setText(self.error or ("选择要放进酒杯的额度。" if self.snap else "正在读取额度…"))
        self.listing.clear()
        if self.snap:
            for row in self.snap.rows:
                extra="  ·  "+row.value if row.percent is not None and row.value else ""
                line=f"{row.label}    {row.display()}{extra}"
                reset=reset_label(row)
                item=QListWidgetItem(line+("\n"+reset if reset else ""))
                item.setData(Qt.ItemDataRole.UserRole,row.key)
                self.listing.addItem(item)
                if row.key==self.row().key:
                    self.listing.setCurrentItem(item)

    def select_row(self,item):
        self.prefs.setValue("selected/"+self.provider,item.data(Qt.ItemDataRole.UserRole))
        self.last_level=self.level()
        self.update()


def main():
    smoke = "--smoke-test" in sys.argv
    if smoke:
        os.environ["QT_QPA_PLATFORM"]="offscreen"
    app=QApplication(sys.argv)
    app.setApplicationName("万魔殿酒单")
    app.setWindowIcon(QIcon(str(ART)))
    widget=Pet(start=not smoke)
    if smoke:
        widget.show()
        app.processEvents()
        if widget.art.isNull() or widget.grab().isNull():
            sys.exit(1)
        return
    widget.show()
    sys.exit(app.exec())


if __name__=="__main__":
    main()
