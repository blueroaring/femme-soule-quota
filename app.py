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
from wine_list import WineList, WIDTH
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
        self.glass = QPixmap(str(MEDIA/"coupe.png")).scaledToWidth(160,Qt.TransformationMode.SmoothTransformation)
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
        self.last_line=None
        self.hop_path=None
        self.hop_clock=QTimer(self,interval=32)
        self.hop_clock.timeout.connect(self.step_hop)
        self.idle_due=None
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
        self.preferred_scale=self.prefs.value("size",100,type=int)/100
        self.scale=self.preferred_scale
        self.delay=self.prefs.value("delay",12,type=int)
        self.idle_hops=self.prefs.value("idleHops",True,type=bool)
        self.shuffle=self.prefs.value("randomReactions",True,type=bool)
        self.lines=playlist(self.prefs)
        self.reflow()
        
        self.sound.setIconSize(QSize(round(14*self.scale),round(14*self.scale)))
        self.last_host=None
        self.update_mask()

    def reflow(self):
        rows = compact_rows(self.snap)
        rows = (rows[self.offset:]+rows[:self.offset])[:3]
        line = self.lines[self.order[self.page]]["text"] if self.page>=0 else None
        self.card = WineList(self.host,rows,line,self.message,countdown) if self.expanded else None
        self.body_top = self.card.height+8 if self.card else 0
        self.canvas_width = WIDTH if self.card else 132
        target=self.last_host
        scale=self.preferred_scale
        if target:
            dpi=host_scale(target[0])
            scale=min(scale,(target[3]/dpi-24)/self.canvas_width,
                      (target[4]/dpi-44)/(self.body_top+126))
        self.scale=max(0.1,scale)
        self.resize(round(self.canvas_width*self.scale),round((self.body_top+126)*self.scale))
        self.sound.setGeometry(round((self.canvas_width-24)*self.scale),round((self.body_top+99)*self.scale),
                               round(23*self.scale),round(23*self.scale))
        self.update_mask()
        if self.last_host:
            position(self,self.last_host)

    def update_mask(self):
        def rect(x,y,w,h):
            return QRect(*(round(v*self.scale) for v in (x,y,w,h)))
        region=QRegion(rect(self.canvas_width-132,self.body_top,132,126))
        if self.expanded:
            region |= QRegion(rect(0,0,WIDTH,self.body_top))
        self.setMask(region)

    def set_mute_icon(self):
        kind=QStyle.StandardPixmap.SP_MediaVolumeMuted if self.muted else QStyle.StandardPixmap.SP_MediaVolume
        self.sound.setIcon(self.style().standardIcon(kind))
        self.sound.setToolTip("取消静音" if self.muted else "一键静音")
        self.sound.setAccessibleName(self.sound.toolTip())

    def toggle_mute(self):
        self.reset_idle()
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
        self.reflow()
        self.update()

    def keep_open(self):
        self.collapse.stop()
        if self.delay and not self.editing:
            self.collapse.start(self.delay*1000)

    def animate(self):
        if time.monotonic()-self.rise>=0.25:
            self.animation.stop()
        self.update()

    def reset_idle(self):
        self.idle_due=None
        if self.hop_path is not None:
            self.hop_clock.stop()
            self.hop_path=None
            self.sound.show()
            self.movie.stop()
            self.end_animation()

    def start_hop(self,now):
        span,_=travel(self,self.last_host)
        x=self.anchor[0]
        directions=[d for d,room in [(-1,x),(1,1-x)] if span*room>=48*self.scale]
        walk=bool(directions) and random.choice((True,False))
        end=x
        cycles=random.randint(2,3)
        if walk:
            direction=random.choice(directions)
            distance=min(random.uniform(100,220)*self.scale,span*(x if direction<0 else 1-x))
            cycles=max(2,round(distance/(32*self.scale)))
            end=x+direction*distance/span
        self.hop_path=(now,x,end,cycles)
        self.sound.hide()
        self.play_motion("chibi-walk.gif" if walk else "chibi-hop.gif")
        self.hop_clock.start()

    def step_hop(self):
        if self.hop_path is None or not self.last_host:
            self.reset_idle()
            return
        start,x,end,cycles=self.hop_path
        elapsed=min(cycles,max(0,time.monotonic()-start))
        beat=elapsed%1
        phase=int(elapsed)+(1-math.cos(beat*math.pi))/2
        self.anchor[0]=max(0,min(1,x+(end-x)*phase/cycles))
        position(self,self.last_host)
        if elapsed>=cycles:
            self.reset_idle()

    def track(self):
        if (MEDIA.parent/"disabled").exists():
            QApplication.quit()
            return
        if self.editing:
            return
        target = foreground(self.host)
        if not target or target[3]/host_scale(target[0])<160 or target[4]/host_scale(target[0])<180:
            self.reset_idle()
            if self.isVisible():
                self.hide()
                self.fold()
            self.last_host = None
            return
        if target!=self.last_host or not self.isVisible():
            if not self.last_host or target[0]!=self.last_host[0]:
                self.reset_idle()
                attach(self,target[0])
            self.last_host = target
            self.reflow()
            self.show()
            position(self,target)
            self.last_host = target
        now=time.monotonic()
        if self.idle_hops and not self.expanded and self.press is None and not self.movie:
            if self.idle_due is None:
                self.idle_due=now+random.uniform(90,240)
            elif now>=self.idle_due:
                self.start_hop(now)
        if now-self.last_fetch>90:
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
        self.setToolTip(error or "点击举杯，滚轮翻看额度；右键设置")
        self.reflow()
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
        self.reset_idle()
        if not self.expanded:
            self.order=list(range(len(self.lines)))
            if self.shuffle:
                random.shuffle(self.order)
                if len(self.order)>1 and self.order[0]==self.last_line:
                    other=random.randrange(1,len(self.order))
                    self.order[0],self.order[other]=self.order[other],self.order[0]
            self.page=-1
            self.expanded=True
            self.rise=time.monotonic()
            self.animation.start()
            self.play_motion("toast.gif")
            if time.monotonic()-self.last_fetch>8:
                self.refresh()
        elif self.page+1<len(self.order):
            self.page+=1
            self.last_line=self.order[self.page]
            line=self.lines[self.last_line]
            self.play_motion(line["gif"])
            self.play_voice(line["wav"],self.volume)
        else:
            self.fold()
            return
        self.keep_open()
        self.reflow()
        self.update()

    def end_animation(self):
        if self.movie:
            self.movie.deleteLater()
            self.movie=None
        self.update()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.reset_idle()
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
        self.reset_idle()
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
                             "idleHops":panel.hops.isChecked(),"randomReactions":panel.shuffle.isChecked(),"playlist":json.dumps(panel.values(),ensure_ascii=False)}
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
            self.reflow()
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
            self.card.draw(p,self.glass)
            p.restore()
        sprite=self.movie.currentPixmap() if self.movie else self.idle
        if not sprite.isNull():
            bounds=QSize(82,76) if self.hop_path is not None else QSize(120,123)
            size=sprite.size().scaled(bounds,Qt.AspectRatioMode.KeepAspectRatio)
            if self.hop_path and self.hop_path[2]>self.hop_path[1]:
                p.translate(2*(self.canvas_width-64),0)
                p.scale(-1,1)
            p.drawPixmap(QRectF(self.canvas_width-64-size.width()/2,self.body_top+126-size.height(),size.width(),size.height()),sprite,QRectF(sprite.rect()))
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
        for egg in ("chibi-hop.gif","chibi-walk.gif"):
            assert QMovie(str(MEDIA/egg)).isValid()
        assert not view.idle.isNull() and not view.glass.isNull()
        for cut in REACTIONS:
            assert QMovie(str(MEDIA/(cut+".gif"))).isValid() and (MEDIA/(cut+".wav")).stat().st_size>1000
        return
    view.track()
    sys.exit(app.exec())
