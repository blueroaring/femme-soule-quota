"""Measured text and artwork for the floating wine list."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QLinearGradient,
                           QPainterPath, QPen, QTextLayout, QTextOption)

WIDTH = 316
LEFT = 22
INNER = WIDTH - 2 * LEFT
INK = "#392335"
PLUM = "#702f49"
MUTED = "#765969"
GOLD = "#ba9158"


@lru_cache
def family(kind):
    directory = Path(__file__).resolve().parent / "media"
    font_id = QFontDatabase.addApplicationFont(str(directory / f"soule-{kind}.ttf"))
    names = QFontDatabase.applicationFontFamilies(font_id)
    if names:
        return names[0]
    return "serif" if kind == "serif" else "sans-serif"


def font(kind, size):
    result = QFont(family(kind))
    result.setPixelSize(size)
    return result


@dataclass
class Block:
    layout: QTextLayout
    x: float
    y: float
    color: str
    height: float


class WineList:
    def __init__(self, host, rows, dialogue, message, countdown, context=''):
        self.title = host + " 酒单" if dialogue is None else "梵·醺儿"
        self.blocks = []
        self.bars = []
        self.rules = []
        y = 51
        if dialogue is not None:
            y += self.text(dialogue, LEFT + 6, y, INNER - 12, "serif", 17, INK, leading=3)
        elif not rows:
            y += self.text(message, LEFT, y, INNER, "sans", 14, MUTED)
        else:
            for i, row in enumerate(rows):
                if i:
                    self.rules.append(y + 5)
                    y += 14
                y = self.quota_row(row, y, countdown(row.reset))
        if dialogue is None and context:
            self.rules.append(y+5)
            y += 14
            y += self.text(context,LEFT,y,INNER,"sans",12,PLUM)
        self.height = int(y + 18)

    def text(self, value, x, y, width, face, size, color, right=False, leading=1):
        # Qt line breaking operates on graphemes, including mixed CJK and Latin text.
        # Explicit newlines are retained as mandatory breaks in a QTextLayout.
        layout = QTextLayout(value.replace("\n", "\u2028"), font(face, size))
        opt = QTextOption()
        opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        opt.setAlignment(Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft)
        layout.setTextOption(opt)
        height = 0
        layout.beginLayout()
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(width)
            line.setPosition(QPointF(0, height))
            height += line.height() + leading
        layout.endLayout()
        self.blocks.append(Block(layout, x, y, color, height))
        return height

    def quota_row(self, row, y, wait):
        label = {"5 小时":"5 小时额度", "7 天":"每周额度"}.get(row.label,row.label)
        value = ("剩 " if row.percent is not None else "") + row.display()
        value_width = QFontMetricsF(font("sans",16)).horizontalAdvance(value) + 2
        name_width = QFontMetricsF(font("serif",15)).horizontalAdvance(label)
        timing_width = QFontMetricsF(font("sans",12)).horizontalAdvance(wait) + 4 if wait else 0
        inline_time = bool(wait and name_width + value_width + timing_width + 26 <= INNER)
        color = "#a43d5b" if row.percent is not None and row.percent<=20 else INK
        if name_width + value_width + 14 <= INNER:
            right = WIDTH-LEFT
            if inline_time:
                self.text(wait,right-timing_width,y+3,timing_width,"sans",12,MUTED,right=True)
                right -= timing_width + 9
            h = self.text(label, LEFT, y, right-LEFT-value_width-12, "serif", 15, INK)
            v = self.text(value, right-value_width, y, value_width, "sans", 16, color, right=True)
            y += max(h,v)
        else:
            y += self.text(label, LEFT, y, INNER, "serif", 15, INK)
            y += self.text(value, LEFT, y, INNER, "sans", 16, color, right=True)
        if row.percent is not None:
            self.bars.append((y+3, row.percent))
            y += 11
        details = []
        if row.percent is not None and row.value:
            details.append(row.value)
        if wait and not inline_time:
            details.append(wait+" 后重置")
        if details:
            y += self.text("   ·   ".join(details), LEFT, y, INNER, "sans", 12, MUTED, right=True)
        return y

    def draw(self,p,coupe):
        paper = QRectF(2,4,WIDTH-5,self.height-4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#60422d42"))
        p.drawRoundedRect(paper.translated(1,3),13,13)
        wash=QLinearGradient(paper.topLeft(),paper.bottomRight())
        wash.setColorAt(0,QColor("#fffdf6"))
        wash.setColorAt(1,QColor("#fff1eb"))
        p.setPen(QPen(QColor("#865466"),1.25))
        p.setBrush(wash)
        p.drawRoundedRect(paper,13,13)
        p.setPen(QPen(QColor("#dfc49d"),0.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(paper.adjusted(4,4,-4,-4),10,10)
        p.drawPixmap(QRectF(LEFT-3,12,42,27),coupe,QRectF(coupe.rect()))
        p.setFont(font("serif",17))
        p.setPen(QColor(PLUM))
        p.drawText(QRectF(LEFT+46,8,INNER-67,34),Qt.AlignmentFlag.AlignVCenter,self.title)
        p.setPen(QPen(QColor("#dcc29f"),0.8))
        p.drawLine(QPointF(LEFT,44),QPointF(WIDTH-LEFT,44))
        for x, y, size in [(WIDTH-29,25,6),(WIDTH-20,19,2.4)]:
            glint=QPainterPath()
            glint.moveTo(x,y-size)
            glint.quadTo(x,y-0.7,x+size*.65,y)
            glint.quadTo(x+.5,y,x,y+size)
            glint.quadTo(x,y+.7,x-size*.65,y)
            glint.quadTo(x-.5,y,x,y-size)
            p.fillPath(glint,QColor(GOLD))
        for y in self.rules:
            p.setPen(QPen(QColor("#e9d6c9"),0.7))
            p.drawLine(QPointF(LEFT,y),QPointF(WIDTH-LEFT,y))
        for block in self.blocks:
            p.setPen(QColor(block.color))
            block.layout.draw(p,QPointF(block.x,block.y))
        p.setPen(Qt.PenStyle.NoPen)
        for y, pct in self.bars:
            p.setBrush(QColor("#e9dfd8"))
            p.drawRoundedRect(QRectF(LEFT,y,INNER,5),2.5,2.5)
            if pct>0:
                p.setBrush(QColor("#be5371" if pct<=20 else "#388476"))
                p.drawRoundedRect(QRectF(LEFT,y,max(2,INNER*min(100,pct)/100),5),2.5,2.5)
