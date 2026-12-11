"""Corner view shared by the two separately installed host plugins."""
import json
import os
from pathlib import Path
import random
import math
import sys
import threading
import time

from PySide6.QtCore import (Qt, QTimer, Signal, QObject, QRectF, QLockFile,
                            QStandardPaths, QSize, QSettings, QRect, QPointF)
from PySide6.QtGui import QPainter, QPainterPath, QPen, QColor, QFont, QMovie, QPixmap, QRegion, QIcon
from PySide6.QtWidgets import QApplication, QWidget, QMenu, QToolButton, QStyle, QDialog
from quota import Unavailable, antigravity_quota, codex_quota
from nebula import configured_quota
from host_window import foreground, attach, position, travel, host_scale
from preferences import Preferences, default_lines, playlist

MEDIA = Path(__file__).resolve().parent/"media"
REACTIONS = tuple(row["gif"][:-4] for row in default_lines())


def query(host):
    if host == "Antigravity":
        return antigravity_quota()
    try:
        return codex_quota()
    except Unavailable:
        alternate = configured_quota()
        if alternate:
            return alternate
        raise


def countdown(reset):
    if not reset:
        return ""
    minutes = max(0, int((reset-time.time()+59)//60))
    if minutes >= 1440:
        return f"{minutes//1440}d{minutes%1440//60}h"
    if minutes >= 60:
        return f"{minutes//60}h{minutes%60}m"
    return f"{minutes}m"


def compact_rows(snap):
    if not snap:
        return []
    def priority(row):
        if row.key in ("codexprimary","codexsecondary"):
            return 0
        if row.key.endswith(("-5h","-weekly")):
            return 1
        return 2
    return sorted(snap.rows,key=priority)


class Events(QObject):
    done = Signal(object,str)


class Corner(QWidget):
    def __init__(self,host):
        flags = Qt.WindowType
        super().__init__(None,flags.Tool | flags.FramelessWindowHint | flags.WindowStaysOnTopHint |
                         flags.WindowDoesNotAcceptFocus)
        self.host = host
        self.setWindowTitle("梵·醺儿 · "+host)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.resize(260,230)
        self.idle = QPixmap(str(MEDIA/"idle.png"))
        self.movie = None
        self.voice = None
        self.glass = QPixmap(str(MEDIA/"coupe.png"))
        self.page = -1
        self.order = []
        self.press = None
        self.dragged = False
        self.editing = False
        self.rise = 0
        self.snap = None
        self.message = "正在读取额度…"
        self.expanded = False
        self.offset = 0
        self.busy = False
        self.last_fetch = 0
        self.last_host = None
        self.prefs = QSettings("FemmeSoule","Corner"+host)
        self.muted = self.prefs.value("mute",False,type=bool)
        self.anchor=[self.prefs.value(k,1.,type=float) for k in ("x","y")]
        self.sound=QToolButton(self)
        self.sound.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.sound.setStyleSheet("QToolButton{background:#fff5f0;border:1px solid #ae7684;border-radius:10px;} QToolButton:hover{background:#ffdcd7;}")
        self.sound.clicked.connect(self.toggle_mute)
        self.set_mute_icon()
        self.apply_preferences()
        self.setToolTip("点击举杯，继续点翻台词；拖动移位，右键设置")
        self.animation=QTimer(self,interval=16)
        self.animation.timeout.connect(self.animate)
        self.events = Events(self)
        self.events.done.connect(self.received)
        self.follow = QTimer(self,interval=160)
        self.follow.timeout.connect(self.track)
        self.follow.start()
        self.collapse = QTimer(self,interval=8000,singleShot=True)
        self.collapse.timeout.connect(self.fold)
        self.update_mask()

    def apply_preferences(self):
        self.volume=self.prefs.value("volume",75,type=int)
        self.scale=self.prefs.value("size",100,type=int)/100
        self.delay=self.prefs.value("delay",12,type=int)
        self.shuffle=self.prefs.value("shuffle",False,type=bool)
        self.lines=playlist(self.prefs)
        self.resize(round(260*self.scale),round(250*self.scale))
        self.sound.setGeometry(round(236*self.scale),round(223*self.scale),
                               round(23*self.scale),round(23*self.scale))
        self.sound.setIconSize(QSize(round(14*self.scale),round(14*self.scale)))
        self.last_host=None
        self.update_mask()

    def update_mask(self):
        def rect(x,y,w,h):
            return QRect(*(round(v*self.scale) for v in (x,y,w,h)))
        region=QRegion(rect(137,122,123,128))
        if self.expanded:
            region |= QRegion(rect(0,0,256,163))
        self.setMask(region)

    def set_mute_icon(self):
        kind=QStyle.StandardPixmap.SP_MediaVolumeMuted if self.muted else QStyle.StandardPixmap.SP_MediaVolume
        self.sound.setIcon(self.style().standardIcon(kind))
        self.sound.setToolTip("取消静音" if self.muted else "一键静音")
        self.sound.setAccessibleName(self.sound.toolTip())

    def toggle_mute(self):
        self.muted=not self.muted
        self.prefs.setValue("mute",self.muted)
        if self.muted:
            self.stop_voice()
        self.set_mute_icon()

    def stop_voice(self):
        if self.voice:
            self.voice.stop()
            self.voice=None

    def play_voice(self,path,volume):
        self.stop_voice()
        if self.muted or not volume:
            return
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
        from pygame import mixer, error
        try:
            if not mixer.get_init():
                mixer.init(frequency=24000,size=-16,channels=1,buffer=512)
            sound=mixer.Sound(str(MEDIA/path))
            sound.set_volume(volume/100)
            self.voice=sound.play()
        except (error,OSError):
            self.setToolTip("语音未能播放，请检查输出设备或在设置中更换 WAV。")

    def fold(self):
        self.expanded=False
        self.page=-1
        self.stop_voice()
        self.collapse.stop()
        self.animation.stop()
        self.update_mask()
        self.update()

    def keep_open(self):
        self.collapse.stop()
        if self.delay and not self.editing:
            self.collapse.start(self.delay*1000)

    def animate(self):
        if time.monotonic()-self.rise>=0.25:
            self.animation.stop()
        self.update()

    def track(self):
        if (MEDIA.parent/"disabled").exists():
            QApplication.quit()
            return
        if self.editing:
            return
        target = foreground(self.host)
        if not target or target[3]/host_scale(target[0])<self.width()+24 or target[4]/host_scale(target[0])<self.height()+44:
            if self.isVisible():
                self.hide()
                self.fold()
            self.last_host = None
            return
        if target!=self.last_host or not self.isVisible():
            if not self.last_host or target[0]!=self.last_host[0]:
                attach(self,target[0])
            position(self,target)
            self.show()
            position(self,target)
            self.last_host = target
        if time.monotonic()-self.last_fetch>90:
            self.refresh()

    def refresh(self):
        if self.busy:
            return
        self.last_fetch = time.monotonic()
        self.busy = True
        def worker():
            try:
                snap,error=query(self.host),""
            except Unavailable as exc:
                snap,error=None,str(exc)
            except Exception:
                snap,error=None,"额度暂不可用"
            self.events.done.emit(snap,error)
        threading.Thread(target=worker,daemon=True).start()

    def received(self,snap,error):
        self.busy = False
        self.snap,self.message = snap,error
        self.offset = min(self.offset,max(0,len(compact_rows(snap))-1))
        self.setToolTip(error or "点角色碰杯；滚轮翻看额度；右键切换语音")
        self.update()

    def play_motion(self,file):
        if self.movie:
            self.movie.stop()
            self.movie.deleteLater()
        self.movie=QMovie(str(MEDIA/file),parent=self)
        self.movie.frameChanged.connect(self.update)
        self.movie.finished.connect(self.end_animation)
        self.movie.start()

    def react(self):
        if not self.expanded:
            self.order=list(range(len(self.lines)))
            if self.shuffle:
                random.shuffle(self.order)
            self.page=-1
            self.expanded=True
            self.rise=time.monotonic()
            self.animation.start()
            self.play_motion("toast.gif")
            if time.monotonic()-self.last_fetch>8:
                self.refresh()
        elif self.page+1<len(self.order):
            self.page+=1
            line=self.lines[self.order[self.page]]
            self.play_motion(line["gif"])
            self.play_voice(line["wav"],self.volume)
        else:
            self.fold()
            return
        self.keep_open()
        self.update_mask()
        self.update()

    def end_animation(self):
        if self.movie:
            self.movie.deleteLater()
            self.movie=None
        self.update()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.press=event.globalPosition()
            self.start_anchor=list(self.anchor)
            self.dragged=False
            self.collapse.stop()

    def mouseMoveEvent(self,event):
        if self.press is None or not self.last_host:
            return
        delta=event.globalPosition()-self.press
        if delta.manhattanLength()>=QApplication.startDragDistance():
            self.dragged=True
        if self.dragged:
            spans=travel(self,self.last_host)
            self.anchor=[max(0,min(1,a+d/span)) if span else a
                         for a,d,span in zip(self.start_anchor,(delta.x(),delta.y()),spans)]
            position(self,self.last_host)

    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or self.press is None:
            return
        self.press=None
        if self.dragged:
            for key,value in zip(("x","y"),self.anchor):
                self.prefs.setValue(key,value)
            if self.expanded:
                self.keep_open()
        else:
            self.react()

    def contextMenuEvent(self,event):
        self.editing=True
        self.collapse.stop()
        try:
            menu=QMenu(self)
            settings=menu.addAction("挂件设置与台词…")
            mute=menu.addAction("取消静音" if self.muted else "一键静音")
            quota=menu.addAction("查看最新额度")
            reset=menu.addAction("归位到右下角")
            choice=menu.exec(event.globalPos())
            if choice==settings:
                panel=Preferences(self)
                if panel.exec()==QDialog.DialogCode.Accepted:
                    changes={"volume":panel.volume.value(),"size":panel.size.value(),"delay":panel.delay.value(),
                             "shuffle":panel.shuffle.isChecked(),"playlist":json.dumps(panel.values(),ensure_ascii=False)}
                    for key,value in changes.items():
                        self.prefs.setValue(key,value)
                    self.fold()
                    self.apply_preferences()
                panel.deleteLater()
            elif choice==mute:
                self.toggle_mute()
            elif choice==quota:
                self.fold()
                self.react()
                self.refresh()
            elif choice==reset:
                self.anchor=[1.,1.]
                for k in ("x","y"):
                    self.prefs.setValue(k,1.)
                self.last_host=None
            menu.deleteLater()
        finally:
            self.editing=False
            self.stop_voice()
            if self.expanded:
                self.keep_open()

    def wheelEvent(self,event):
        rows=compact_rows(self.snap)
        if rows and event.angleDelta().y():
            if not self.expanded:
                self.react()
            self.stop_voice()
            self.page=-1
            self.offset=(self.offset+(1 if event.angleDelta().y()<0 else -1))%len(rows)
            self.keep_open()
            self.update()
        event.accept()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.SmoothPixmapTransform)
        p.scale(self.scale,self.scale)
        if self.expanded:
            p.save()
            phase=max(0,min(1,(time.monotonic()-self.rise)/0.25))
            p.translate(0,14*(1-phase)**2)
            p.drawPixmap(QRectF(2,0,248,150),self.glass,QRectF(self.glass.rect()))
            font=QFont("Microsoft YaHei UI" if sys.platform=="win32" else "PingFang SC")
            font.setPixelSize(12)
            font.setBold(True)
            p.setFont(font)
            p.setPen(QColor("#503142"))
            center=Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap
            if self.page>=0:
                text=self.lines[self.order[self.page]]["text"]
                if len(text)>40:
                    font.setPixelSize(10)
                    p.setFont(font)
                p.drawText(QRectF(39,30,174,54),center,text)
            else:
                rows=compact_rows(self.snap)
                selected=(rows[self.offset:]+rows[:self.offset])[:2]
                if not selected:
                    p.drawText(QRectF(37,30,178,54),center,self.message)
                for i,row in enumerate(selected):
                    label={"5 小时":"5h 额度","7 天":"周额度","APINebula · 令牌上限":"令牌上限",
                           "APINebula · 令牌额度":"令牌额度","累计已用配额":"累计已用"}.get(row.label,row.label)
                    value=row.display()
                    wait=countdown(row.reset)
                    if wait:value+=" · "+wait
                    y=33+i*23
                    p.setPen(QColor("#503142"))
                    p.drawText(QRectF(43,y,82,16),Qt.AlignmentFlag.AlignVCenter,
                               p.fontMetrics().elidedText(label,Qt.TextElideMode.ElideRight,80))
                    p.drawText(QRectF(122,y,86,16),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,
                               p.fontMetrics().elidedText(value,Qt.TextElideMode.ElideRight,86))
                    if row.percent is not None:
                        p.setPen(Qt.PenStyle.NoPen)
                        p.setBrush(QColor("#e5d8d6"))
                        p.drawRoundedRect(QRectF(45,y+16,160,3),1.5,1.5)
                        if row.percent>0:
                            p.setBrush(QColor("#b94769" if row.percent<=20 else "#659783"))
                            p.drawRoundedRect(QRectF(45,y+16,max(1,160*row.percent/100),3),1.5,1.5)
            p.restore()
        sprite=self.movie.currentPixmap() if self.movie else self.idle
        if not sprite.isNull():
            size=sprite.size().scaled(QSize(120,123),Qt.AspectRatioMode.KeepAspectRatio)
            p.drawPixmap(QRectF(200-size.width()/2,250-size.height(),size.width(),size.height()),sprite,QRectF(sprite.rect()))
        p.end()


def run(host):
    smoke="--smoke-test" in sys.argv
    if smoke:
        os.environ["QT_QPA_PLATFORM"]="offscreen"
    if sys.platform=="darwin":
        from AppKit import NSApplication,NSApplicationActivationPolicyAccessory
        NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    app=QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    folder=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    folder.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(folder/(host+".lock")))
    if not smoke and not lock.tryLock(0):
        return
    view=Corner(host)
    if smoke:
        assert not view.idle.isNull() and not view.glass.isNull()
        for cut in REACTIONS:
            assert QMovie(str(MEDIA/(cut+".gif"))).isValid() and (MEDIA/(cut+".wav")).stat().st_size>1000
        return
    view.track()
    sys.exit(app.exec())
