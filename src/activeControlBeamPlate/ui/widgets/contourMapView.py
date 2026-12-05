"""A field over a rectangle as filled contour bands, seen from above (Figures 7.16 to 7.31).

The plate's displacement, x to the right along its length and y up along its
width, from its corner, drawn at the plate's own proportions. The levels are
symmetric about zero (contourLines): bands below zero shade toward the tabs'
accent, above it toward orange, and the band about zero - where the plate
barely moves - is the page's colour. A scale to the
right gives each band edge's value. Outlines - the actuators - are dashed
over the field, each with its initial.

Moving the mouse over the field shows a cursor labelled with the position and
the value there.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget

from activeControlBeamPlate.services.contourLines import contourLevels, contourSegments
from activeControlBeamPlate.ui.widgets.lineChartView import curveColours
from activeControlBeamPlate.ui.widgets.tabStyling import blend


class ContourMapView(QWidget):
    def __init__(self, title: str = "", unit: str = "m", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        self.unit = unit
        self.x = np.empty(0)
        self.y = np.empty(0)
        self.values = np.empty((0, 0))
        self.levels = np.zeros(1)
        self.segments: list[np.ndarray] = []
        self.outlines: list[tuple[str, float, float, float, float]] = []
        self.cursor: QPointF | None = None
        self.image: tuple[tuple[int, ...], QImage] | None = None  # by the colours it used
        self.setMinimumHeight(300)
        self.setMouseTracking(True)
        application = QApplication.instance()
        if application is not None:
            application.paletteChanged.connect(self.update)  # Help > Theme

    def setField(self, x: np.ndarray, y: np.ndarray, values: np.ndarray,
                 outlines: Sequence[tuple[str, float, float, float, float]] = ()) -> None:
        """`values`: rows along y, columns along x. Outlines: (name, left, bottom, right, top)."""
        self.x, self.y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        self.values = np.asarray(values, dtype=float)
        self.levels = contourLevels(self.values)
        self.segments = [contourSegments(self.values, level) for level in self.levels]
        self.outlines = list(outlines)
        self.cursor = None
        self.image = None
        self.update()

    def setTitle(self, title: str) -> None:
        self.title = title
        self.update()

    def clear(self) -> None:
        self.setField(np.empty(0), np.empty(0), np.empty((0, 0)))

    def hasField(self) -> bool:
        return self.values.size > 0

    # ------------------------------------------------------------ geometry ----

    def mapRect(self) -> QRectF:
        """Where the field is drawn, in its own proportions: under the title, left of the scale."""
        lineHeight = self.fontMetrics().height()
        top, bottom = 2.2 * lineHeight, self.height() - lineHeight
        scaleWidth = 7 * lineHeight
        width, height = self.width() - scaleWidth - 2 * lineHeight, bottom - top
        if self.x.size > 1 and self.y.size > 1:
            ratio = (self.x[-1] - self.x[0]) / (self.y[-1] - self.y[0])
            width, height = min(width, height * ratio), min(height, width / ratio)
        left = (self.width() - scaleWidth - width) / 2
        return QRectF(left, top, max(width, 1.0), max(height, 1.0))

    def toScreen(self, rect: QRectF, x: float, y: float) -> QPointF:
        """A position in the field's units to the widget, y up."""
        fx = (x - self.x[0]) / (self.x[-1] - self.x[0])
        fy = (y - self.y[0]) / (self.y[-1] - self.y[0])
        return QPointF(rect.left() + fx * rect.width(), rect.bottom() - fy * rect.height())

    # ------------------------------------------------------------ painting ----

    def colours(self) -> tuple[QColor, QColor, QColor, QColor]:
        application = QApplication.instance()
        palette = application.palette() if application is not None else self.palette()
        page = palette.color(QPalette.ColorRole.Window)
        ink = palette.color(QPalette.ColorRole.WindowText)
        negative, positive = curveColours(page)[:2]
        return page, ink, negative, positive

    def bandColour(self, index: int, page: QColor, negative: QColor, positive: QColor
                   ) -> QColor:
        """The colour between level `index` and the next: deeper the further from zero."""
        middle = (len(self.levels) - 2) / 2  # the band about zero
        centre = index - middle
        depth = min(abs(centre) / max(middle, 1.0), 1.0)
        return blend(page, negative if centre < 0 else positive, 0.9 * depth)

    def fieldImage(self, page: QColor, negative: QColor, positive: QColor) -> QImage:
        """The bands, a pixel per grid point, top row the largest y; kept until they change."""
        key = (page.rgb(), negative.rgb(), positive.rgb())
        if self.image is not None and self.image[0] == key:
            return self.image[1]
        rows, columns = self.values.shape
        bands = np.clip(np.searchsorted(self.levels, self.values) - 1, 0, len(self.levels) - 2)
        palette = np.array([self.bandColour(i, page, negative, positive).rgb()
                            for i in range(len(self.levels) - 1)], dtype=np.uint32)
        pixels = np.ascontiguousarray(palette[bands][::-1])
        image = QImage(pixels.data, columns, rows, 4 * columns, QImage.Format.Format_RGB32).copy()
        self.image = (key, image)
        return image

    def paintEvent(self, _event: object) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        page, ink, negative, positive = self.colours()
        lineHeight = self.fontMetrics().height()
        painter.setPen(ink)
        painter.drawText(QRectF(0, 0, self.width(), 2 * lineHeight),
                         Qt.AlignmentFlag.AlignCenter, self.title)
        rect = self.mapRect()
        if self.hasField() and len(self.levels) > 1:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(rect, self.fieldImage(page, negative, positive))
            self.paintLines(painter, rect, page, ink)
            self.paintOutlines(painter, rect, ink)
            self.paintScale(painter, rect, page, ink, negative, positive)
            self.paintCursor(painter, rect, page, ink)
        painter.setPen(QPen(blend(page, ink, 0.6), 1))
        painter.drawRect(rect)
        painter.end()

    def paintLines(self, painter: QPainter, rect: QRectF, page: QColor, ink: QColor) -> None:
        rows, columns = self.values.shape
        sx, sy = rect.width() / (columns - 1), rect.height() / (rows - 1)
        painter.setPen(QPen(blend(page, ink, 0.4), 0.8))
        for segments in self.segments:
            for (x0, y0), (x1, y1) in segments:
                painter.drawLine(QPointF(rect.left() + x0 * sx, rect.bottom() - y0 * sy),
                                 QPointF(rect.left() + x1 * sx, rect.bottom() - y1 * sy))

    def paintOutlines(self, painter: QPainter, rect: QRectF, ink: QColor) -> None:
        pen = QPen(ink, 1.2)
        pen.setStyle(Qt.PenStyle.DashLine)
        for name, left, bottom, right, top in self.outlines:
            corner, opposite = self.toScreen(rect, left, top), self.toScreen(rect, right, bottom)
            box = QRectF(corner, opposite)
            painter.setPen(pen)
            painter.drawRect(box)
            painter.setPen(ink)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, name[:1])

    def paintScale(self, painter: QPainter, rect: QRectF, page: QColor, ink: QColor,
                   negative: QColor, positive: QColor) -> None:
        lineHeight = self.fontMetrics().height()
        left = rect.right() + 1.2 * lineHeight
        bands = len(self.levels) - 1
        step = rect.height() / bands
        for index in range(bands):
            box = QRectF(left, rect.bottom() - (index + 1) * step, lineHeight, step)
            painter.fillRect(box, self.bandColour(index, page, negative, positive))
        painter.setPen(QPen(blend(page, ink, 0.6), 1))
        painter.drawRect(QRectF(left, rect.top(), lineHeight, rect.height()))
        painter.setPen(ink)
        labelEvery = max(1, int(np.ceil(1.2 * lineHeight / step)))
        for index, level in enumerate(self.levels):
            if index % labelEvery and index not in (0, bands):
                continue
            y = rect.bottom() - index * step
            text = f"{level:.1e}"
            painter.drawText(QRectF(left + 1.4 * lineHeight, y - lineHeight / 2,
                                    6 * lineHeight, lineHeight),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)

    # ------------------------------------------------------------ cursor ----

    def valueAt(self, x: float, y: float) -> float:
        """The field at a position, from the nearest grid point."""
        column = int(np.argmin(np.abs(self.x - x)))
        row = int(np.argmin(np.abs(self.y - y)))
        return float(self.values[row, column])

    def cursorText(self, x: float, y: float) -> str:
        return f"x = {x:.0f} mm, y = {y:.0f} mm\nw = {self.valueAt(x, y):.3e} {self.unit}"

    def paintCursor(self, painter: QPainter, rect: QRectF, page: QColor, ink: QColor) -> None:
        if self.cursor is None:
            return
        fx = (self.cursor.x() - rect.left()) / rect.width()
        fy = (rect.bottom() - self.cursor.y()) / rect.height()
        x = self.x[0] + fx * (self.x[-1] - self.x[0])
        y = self.y[0] + fy * (self.y[-1] - self.y[0])
        painter.setPen(QPen(ink, 1))
        painter.drawEllipse(self.cursor, 3, 3)
        text = self.cursorText(x, y)
        metrics = self.fontMetrics()
        box = QRectF(metrics.boundingRect(0, 0, 400, 400, 0, text)).adjusted(-6, -4, 6, 4)
        box.moveTopLeft(QPointF(rect.left() + 4, rect.top() + 4))
        painter.fillRect(box, page)
        painter.setPen(QPen(blend(page, ink, 0.4), 1))
        painter.drawRect(box)
        painter.setPen(ink)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def moveCursorTo(self, position: QPointF) -> bool:
        """Show the cursor at `position`; not off the field."""
        inside = self.hasField() and self.mapRect().contains(position)
        self.cursor = QPointF(position) if inside else None
        self.update()
        return inside

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.moveCursorTo(event.position())
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: object) -> None:
        self.cursor = None
        self.update()
        super().leaveEvent(event)
