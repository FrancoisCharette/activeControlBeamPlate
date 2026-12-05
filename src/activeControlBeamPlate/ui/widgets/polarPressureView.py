"""Sound pressure levels over a quarter or half circle above a baffled structure.

The structure lies along the bottom between two infinite baffles, held at
its ends as the thesis draws them - a hatched wall where it is clamped, a
small triangle where it is pinned. Over it, a quarter circle for the beam
(Figures 4.17 to 4.22): θ runs from 0° along the normal (straight up) to 90°
along the beam toward its right end. For the plate (Figures 7.16 to 7.23), a
half circle (`halfCircle`) from -90° on the left to 90° on the right. The
distance from the middle is the level, in dB, rings every 10 dB over 80 dB
below the highest whole ten. A level below that is drawn at the middle.

Each curve is drawn as the line graphs draw theirs - the tabs' accent then
orange, solid then dotted - with a dot every 10°, as the thesis marks them.
Moving the mouse over the quarter circle shows a cursor along the nearest
angle, labelled with every curve's level there.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget

from activeControlBeamPlate.ui.widgets.lineChartView import curveColours, lineStyles
from activeControlBeamPlate.ui.widgets.tabStyling import blend

span = 80.0  # dB from the centre to the outer ring
ringStep = 10.0
labelStep = 20.0
spokeStep = 10.0  # degrees
baffleLabel = "Infinite Baffle"


def scaleTop(levels: Sequence[np.ndarray]) -> float:
    """The outer ring: the whole ten at or above the highest finite level."""
    finite = [float(np.max(row[np.isfinite(row)])) for row in levels if np.any(np.isfinite(row))]
    return 10.0 * math.ceil(max(finite) / 10.0) if finite else 0.0


class PolarPressureView(QWidget):
    def __init__(self, curveNames: Sequence[str], title: str = "",
                 parent: QWidget | None = None, halfCircle: bool = False,
                 spanLabel: str = "Lₓ") -> None:
        super().__init__(parent)
        self.curveNames = tuple(curveNames)
        self.title = title
        self.halfCircle = halfCircle
        self.lowestAngle = -90.0 if halfCircle else 0.0
        self.spanLabel = spanLabel  # under the structure: the side seen
        self.angles = np.empty(0)  # degrees
        self.levels: list[np.ndarray] = []
        self.ends = ("free", "free")
        self.top = 0.0
        self.cursorIndex: int | None = None
        self.setMinimumHeight(320)
        self.setMouseTracking(True)
        application = QApplication.instance()
        if application is not None:
            application.paletteChanged.connect(self.update)  # Help > Theme

    # ------------------------------------------------------------ content ----

    def setCurves(self, angles: np.ndarray, levels: Sequence[np.ndarray]) -> None:
        if len(levels) != len(self.curveNames):
            raise ValueError(f"This plot draws {len(self.curveNames)} curves, not {len(levels)}.")
        self.angles = np.asarray(angles, dtype=float)
        self.levels = [np.asarray(row, dtype=float) for row in levels]
        self.top = scaleTop(self.levels)
        self.cursorIndex = None
        self.update()

    def setEnds(self, ends: tuple[str, str]) -> None:
        """How the beam is held at its left and right ends: clamped, pinned or free."""
        self.ends = ends
        self.update()

    def setTitle(self, title: str) -> None:
        self.title = title
        self.update()

    def clear(self) -> None:
        self.angles = np.empty(0)
        self.levels = []
        self.cursorIndex = None
        self.update()

    def ringLabels(self) -> list[str]:
        """The rings' labels, inside out, as drawn."""
        floor = self.top - span
        count = int(span // labelStep)
        labels = [f"{floor + labelStep * (i + 1):g}" for i in range(count)]
        return labels[:-1] + [labels[-1] + " dB"]

    # ------------------------------------------------------------ geometry ----

    def frame(self) -> tuple[QPointF, float]:
        """The structure's middle, where the circle is centred, and the circle's radius."""
        lineHeight = self.fontMetrics().height()
        titleSpace = 2.2 * lineHeight
        baffleSpace = 3.4 * lineHeight
        others = titleSpace + baffleSpace + lineHeight
        radius = max(10.0, min(self.height() - others, self.width() / 2 - 3 * lineHeight))
        slack = max(0.0, self.height() - others - radius) / 2  # taller than it needs: centre it
        origin = QPointF(self.width() / 2, slack + titleSpace + lineHeight / 2 + radius)
        return origin, radius

    def pointAt(self, origin: QPointF, radius: float, angle: float, level: float) -> QPointF:
        fraction = 0.0 if not np.isfinite(level) else min(max((level - self.top + span) / span,
                                                              0.0), 1.0)
        theta = math.radians(angle)
        return QPointF(origin.x() + fraction * radius * math.sin(theta),
                       origin.y() - fraction * radius * math.cos(theta))

    # ------------------------------------------------------------ painting ----

    def colours(self) -> tuple[QColor, QColor, list[QColor]]:
        application = QApplication.instance()
        palette = application.palette() if application is not None else self.palette()
        page = palette.color(QPalette.ColorRole.Window)
        ink = palette.color(QPalette.ColorRole.WindowText)
        return page, ink, curveColours(page)

    def paintEvent(self, _event: object) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        page, ink, curves = self.colours()
        origin, radius = self.frame()
        painter.setPen(ink)
        painter.drawText(QRectF(0, 0, self.width(), 2 * self.fontMetrics().height()),
                         Qt.AlignmentFlag.AlignCenter, self.title)
        self.paintGrid(painter, origin, radius, page, ink)
        self.paintBeam(painter, origin, radius, page, ink)
        if self.angles.size:
            self.paintCurves(painter, origin, radius, curves)
            self.paintLegend(painter, ink, curves)
            self.paintCursor(painter, origin, radius, page, ink, curves)
        painter.end()

    def paintGrid(self, painter: QPainter, origin: QPointF, radius: float, page: QColor,
                  ink: QColor) -> None:
        painter.setPen(QPen(blend(page, ink, 0.22), 1))
        rings = int(span // ringStep)
        for ring in range(1, rings + 1):
            r = radius * ring / rings
            painter.drawArc(QRectF(origin.x() - r, origin.y() - r, 2 * r, 2 * r), 0,
                            int(90 - self.lowestAngle) * 16)
        for spoke in np.arange(self.lowestAngle, 90.0 + 1e-9, spokeStep):
            painter.drawLine(origin, self.pointAt(origin, radius, spoke, self.top))
        painter.setPen(ink)
        lineHeight = self.fontMetrics().height()
        for index, label in enumerate(self.ringLabels()):
            r = radius * (index + 1) * labelStep / span
            box = QRectF(origin.x() - 8 * lineHeight, origin.y() - r - lineHeight / 2,
                         8 * lineHeight - 4, lineHeight)
            painter.drawText(box, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             label)

    def paintBeam(self, painter: QPainter, origin: QPointF, radius: float, page: QColor,
                  ink: QColor) -> None:
        lineHeight = self.fontMetrics().height()
        half = 0.42 * radius
        thickness = max(3.0, lineHeight * 0.3)
        beam = QRectF(origin.x() - half, origin.y(), 2 * half, thickness)
        painter.fillRect(beam, blend(page, ink, 0.55))
        baffleTop, baffleHeight = origin.y() + 2, 1.6 * lineHeight
        gap = 0.25 * lineHeight
        painter.setPen(QPen(blend(page, ink, 0.5), 1))
        for left, right in ((4.0, beam.left() - gap), (beam.right() + gap, self.width() - 4.0)):
            if right - left < 4:
                continue
            box = QRectF(left, baffleTop, right - left, baffleHeight)
            painter.fillRect(box, blend(page, ink, 0.1))
            painter.drawRect(box)
            painter.setPen(ink)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, baffleLabel)
            painter.setPen(QPen(blend(page, ink, 0.5), 1))
        for x, end, side in ((beam.left(), self.ends[0], -1), (beam.right(), self.ends[1], 1)):
            self.paintEnd(painter, x, origin.y(), thickness, end, side, ink)
        # L_x, under the beam.
        y = baffleTop + baffleHeight + 0.6 * lineHeight
        painter.setPen(QPen(ink, 1))
        painter.drawLine(QPointF(beam.left(), y), QPointF(beam.right(), y))
        for x, direction in ((beam.left(), 1), (beam.right(), -1)):
            painter.drawLine(QPointF(x, y), QPointF(x + direction * 6, y - 3))
            painter.drawLine(QPointF(x, y), QPointF(x + direction * 6, y + 3))
        label = QRectF(origin.x() - 1.5 * lineHeight, y - lineHeight / 2, 3 * lineHeight,
                       lineHeight)
        painter.fillRect(label, page)
        painter.drawText(label, Qt.AlignmentFlag.AlignCenter, self.spanLabel)

    def paintEnd(self, painter: QPainter, x: float, y: float, thickness: float, end: str,
                 side: int, ink: QColor) -> None:
        """A hatched wall where the beam is clamped, a triangle where it is pinned."""
        painter.setPen(QPen(ink, 1))
        size = 2.2 * thickness + 4
        if end == "clamped":
            painter.drawLine(QPointF(x, y - size), QPointF(x, y + thickness + size))
            for step in range(5):
                top = y - size + step * (2 * size + thickness) / 5
                painter.drawLine(QPointF(x, top), QPointF(x + side * 5, top + 5))
        elif end == "pinned":
            path = QPainterPath(QPointF(x, y + thickness))
            path.lineTo(x - size / 2, y + thickness + size)
            path.lineTo(x + size / 2, y + thickness + size)
            path.closeSubpath()
            painter.drawPath(path)

    def paintCurves(self, painter: QPainter, origin: QPointF, radius: float,
                    curves: list[QColor]) -> None:
        marks = np.isclose(np.mod(self.angles, spokeStep), 0.0) | np.isclose(
            np.mod(self.angles, spokeStep), spokeStep)
        for row, colour, style in zip(self.levels, curves, lineStyles, strict=False):
            points = [self.pointAt(origin, radius, a, v) for a, v in zip(self.angles, row,
                                                                          strict=True)]
            pen = QPen(colour, 1.8)
            pen.setStyle(style)
            painter.setPen(pen)
            painter.drawPolyline(points)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(colour)
            for point, marked in zip(points, marks, strict=True):
                if marked:
                    painter.drawEllipse(point, 2.6, 2.6)
            painter.setBrush(Qt.BrushStyle.NoBrush)

    def paintLegend(self, painter: QPainter, ink: QColor, curves: list[QColor]) -> None:
        lineHeight = self.fontMetrics().height()
        x, y = 1.0 * lineHeight, 2.6 * lineHeight
        for name, colour, style in zip(self.curveNames, curves, lineStyles, strict=False):
            pen = QPen(colour, 1.8)
            pen.setStyle(style)
            painter.setPen(pen)
            painter.drawLine(QPointF(x, y), QPointF(x + 2.2 * lineHeight, y))
            painter.setPen(ink)
            painter.drawText(QPointF(x + 2.6 * lineHeight, y + lineHeight * 0.35), name)
            y += 1.3 * lineHeight

    # ------------------------------------------------------------ cursor ----

    def cursorText(self, index: int) -> str:
        lines = [f"θ = {self.angles[index]:g}°"]
        for name, row in zip(self.curveNames, self.levels, strict=True):
            level = row[index]
            shown = f"{level:.1f} dB" if np.isfinite(level) and level > -200 else "none"
            lines.append(f"{name.split()[0]} = {shown}")
        return "\n".join(lines)

    def paintCursor(self, painter: QPainter, origin: QPointF, radius: float, page: QColor,
                    ink: QColor, curves: list[QColor]) -> None:
        if self.cursorIndex is None:
            return
        angle = self.angles[self.cursorIndex]
        pen = QPen(ink, 1)
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.drawLine(origin, self.pointAt(origin, radius, angle, self.top))
        painter.setPen(Qt.PenStyle.NoPen)
        for row, colour in zip(self.levels, curves, strict=False):
            painter.setBrush(colour)
            painter.drawEllipse(self.pointAt(origin, radius, angle, row[self.cursorIndex]), 4, 4)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        text = self.cursorText(self.cursorIndex)
        metrics = self.fontMetrics()
        box = QRectF(metrics.boundingRect(0, 0, 400, 400, 0, text)).adjusted(-6, -4, 6, 4)
        box.moveTopLeft(QPointF(self.width() - box.width() - 8, 2.4 * metrics.height()))
        painter.fillRect(box, page)
        painter.setPen(QPen(blend(page, ink, 0.4), 1))
        painter.drawRect(box)
        painter.setPen(ink)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def moveCursorTo(self, position: QPointF) -> bool:
        """Show the cursor along the angle nearest `position`; not off the circle drawn."""
        origin, radius = self.frame()
        dx, dy = position.x() - origin.x(), origin.y() - position.y()
        left = -2 if not self.halfCircle else -radius * 1.05
        if not self.angles.size or dx < left or dy < -2 or math.hypot(dx, dy) > radius * 1.05:
            self.cursorIndex = None
            self.update()
            return False
        sideways = dx if self.halfCircle else max(dx, 0.0)
        angle = math.degrees(math.atan2(sideways, max(dy, 0.0)))
        self.cursorIndex = int(np.argmin(np.abs(self.angles - angle)))
        self.update()
        return True

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.moveCursorTo(event.position())
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: object) -> None:
        self.cursorIndex = None
        self.update()
        super().leaveEvent(event)
