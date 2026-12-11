"""Corner view shared by the two separately installed host plugins."""
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
import time

from PySide6.QtCore import (Qt, QTimer, Signal, QObject, QRectF, QLockFile,
                            QStandardPaths, QSize, QSettings)
from PySide6.QtGui import QPainter, QPainterPath, QPen, QColor, QFont, QMovie, QPixmap, QRegion
from PySide6.QtWidgets import QApplication, QWidget
from quota import Unavailable, antigravity_quota, codex_quota
from nebula import configured_quota
from host_window import foreground, attach, position

MEDIA = Path(__file__).resolve().parent/"media"
REACTIONS = ("welcome","toast","sip")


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
        self.last_cut = None
        self.snap = None
        self.message = "正在读取额度…"
        self.expanded = False
        self.offset = 0
        self.busy = False
        self.last_fetch = 0
        self.last_host = None
        self.prefs = QSettings("FemmeSoule","Corner"+host)
        self.muted = self.prefs.value("mute",False,type=bool)
        self.events = Events(self)
        self.events.done.connect(self.received)
        self.follow = QTimer(self,interval=160)
        self.follow.timeout.connect(self.track)
        self.follow.start()
        self.collapse = QTimer(self,interval=8000,singleShot=True)
        self.collapse.timeout.connect(self.fold)
        self.update_mask()

    def update_mask(self):
        region = QRegion(139,104,121,126)
        if self.expanded:
            region |= QRegion(0,0,254,103,QRegion.RegionType.Ellipse)
            region |= QRegion(175,88,54,36)
        self.setMask(region)

    def fold(self):
        self.expanded = False
        self.update_mask()
        self.update()

    def track(self):
        if (MEDIA.parent/"disabled").exists():
            QApplication.quit()
            return
        target = foreground(self.host)
        if not target or target[3]<280 or target[4]<230:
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

    def react(self):
        cut=random.choice([name for name in REACTIONS if name!=self.last_cut])
        self.last_cut=cut
        if self.movie:
            self.movie.stop()
            self.movie.deleteLater()
        self.movie=QMovie(str(MEDIA/(cut+".gif")),parent=self)
        self.movie.frameChanged.connect(self.update)
        self.movie.finished.connect(self.end_animation)
        self.movie.start()
        if not self.muted:
            voice=str(MEDIA/(cut+".wav"))
            if sys.platform=="win32":
                import winsound
                winsound.PlaySound(voice,winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
            elif sys.platform=="darwin":
                if self.voice and self.voice.poll() is None:
                    self.voice.terminate()
                self.voice=subprocess.Popen(["/usr/bin/afplay",voice])
        self.expanded=True
        self.collapse.start()
        self.update_mask()
        if time.monotonic()-self.last_fetch>8:
            self.refresh()
        self.update()

    def end_animation(self):
        if self.movie:
            self.movie.deleteLater()
            self.movie=None
        self.update()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.RightButton:
            self.muted=not self.muted
            self.prefs.setValue("mute",self.muted)
            self.setToolTip("语音已静音" if self.muted else "语音已开启")
        elif event.button()==Qt.MouseButton.LeftButton:
            if event.position().y()<102 and self.expanded:
                self.fold()
            else:
                self.react()

    def wheelEvent(self,event):
        rows=compact_rows(self.snap)
        if rows and event.angleDelta().y():
            self.offset=(self.offset+(1 if event.angleDelta().y()<0 else -1))%len(rows)
            self.expanded=True
            self.update_mask()
            self.collapse.start()
            self.update()
        event.accept()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.SmoothPixmapTransform)
        if self.expanded:
            p.setPen(QPen(QColor("#34375d"),2))
            p.setBrush(QColor("#fffefd"))
            for rect in (QRectF(1,1,250,100),QRectF(178,94,21,13),QRectF(202,111,12,8)):
                p.drawEllipse(rect)
            rows=compact_rows(self.snap)
            selected=(rows[self.offset:]+rows[:self.offset])[:3]
            if not selected:
                p.setPen(QColor("#3a3440"))
                p.drawText(QRectF(34,16,185,68),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,
                           self.message)
            top=51-len(selected)*12
            font=QFont("Microsoft YaHei UI" if sys.platform=="win32" else "PingFang SC")
            font.setPixelSize(11)
            font.setBold(True)
            p.setFont(font)
            for i,row in enumerate(selected):
                y=top+i*24
                label={"5 小时":"5h 额度","7 天":"周额度","APINebula · 令牌上限":"令牌上限",
                       "APINebula · 令牌额度":"令牌额度","累计已用配额":"累计已用"}.get(row.label,row.label)
                value=(("剩 "+row.display()) if row.percent is not None else row.display())
                wait=countdown(row.reset)
                if wait:
                    value+=" · "+wait
                p.setPen(QColor("#302c3b"))
                p.drawText(QRectF(35,y,86,16),Qt.AlignmentFlag.AlignVCenter,
                           p.fontMetrics().elidedText(label,Qt.TextElideMode.ElideRight,86))
                p.drawText(QRectF(121,y,97,16),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,
                           p.fontMetrics().elidedText(value,Qt.TextElideMode.ElideRight,97))
                if row.percent is not None:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor("#e4e4ec"))
                    p.drawRoundedRect(QRectF(35,y+17,183,5),2.5,2.5)
                    p.setBrush(QColor("#d26783" if row.percent<=20 else "#39ab87"))
                    if row.percent>0:
                        p.drawRoundedRect(QRectF(35,y+17,max(1,183*row.percent/100),5),2.5,2.5)
        sprite=self.movie.currentPixmap() if self.movie else self.idle
        if not sprite.isNull():
            size=sprite.size().scaled(QSize(120,123),Qt.AspectRatioMode.KeepAspectRatio)
            p.drawPixmap(QRectF(200-size.width()/2,230-size.height(),size.width(),size.height()),sprite,QRectF(sprite.rect()))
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
        assert not view.idle.isNull()
        for cut in REACTIONS:
            assert QMovie(str(MEDIA/(cut+".gif"))).isValid() and (MEDIA/(cut+".wav")).stat().st_size>1000
        return
    view.track()
    sys.exit(app.exec())
