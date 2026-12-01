"""A cursor for a chart: a vertical line, a dot on the curve and a label with its values.

It is drawn inside the chart, over the plot, at one point of the curve - the
chart decides which - and kept inside the plot area: the label sits beside the
dot and moves to the other side when it would run past the plot's edge. Its
colours are the chart's: the line in the ink, the dot in the curve's accent,
the label on the page's colour.
"""

from __future__ import annotations

from PySide6.QtCharts import QChart, QXYSeries
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsSimpleTextItem,
)

dotRadius = 4.0
labelPadding = 6.0
labelGap = 10.0  # between the dot and the label
aboveEverything = 10.0


class ChartCursor:
    def __init__(self, chart: QChart, series: QXYSeries) -> None:
        self.chart = chart
        self.series = series
        self.line = QGraphicsLineItem(chart)
        self.dot = QGraphicsEllipseItem(chart)
        self.box = QGraphicsRectItem(chart)
        self.label = QGraphicsSimpleTextItem(self.box)
        for item in (self.line, self.dot, self.box):
            item.setZValue(aboveEverything)
        self.hide()

    def setColours(self, ink: QColor, page: QColor, accent: QColor) -> None:
        linePen = QPen(QColor(ink.red(), ink.green(), ink.blue(), 140))
        linePen.setStyle(Qt.PenStyle.DashLine)
        linePen.setWidthF(1.0)
        self.line.setPen(linePen)
        self.dot.setPen(QPen(page, 1.5))
        self.dot.setBrush(QBrush(accent))
        self.box.setPen(QPen(QColor(ink.red(), ink.green(), ink.blue(), 110), 1.0))
        self.box.setBrush(QBrush(QColor(page.red(), page.green(), page.blue(), 235)))
        self.label.setBrush(QBrush(ink))

    def showAt(self, x: float, y: float, text: str) -> None:
        """Mark the curve's point (x, y), in the series' values, and label it `text`."""
        plot = self.chart.plotArea()
        at = self.chart.mapToPosition(QPointF(x, y), self.series)
        self.line.setLine(at.x(), plot.top(), at.x(), plot.bottom())
        self.dot.setRect(QRectF(at.x() - dotRadius, at.y() - dotRadius,
                                2 * dotRadius, 2 * dotRadius))
        self.label.setText(text)
        self.label.setFont(self.chart.font())
        size = self.label.boundingRect().size()
        width, height = size.width() + 2 * labelPadding, size.height() + 2 * labelPadding
        # Beside the dot, up and to the right; the other side where that runs out.
        left = at.x() + labelGap
        if left + width > plot.right():
            left = at.x() - labelGap - width
        top = at.y() - labelGap - height
        if top < plot.top():
            top = at.y() + labelGap
        left = max(plot.left(), min(left, plot.right() - width))
        top = max(plot.top(), min(top, plot.bottom() - height))
        self.box.setRect(QRectF(0, 0, width, height))
        self.box.setPos(left, top)
        self.label.setPos(labelPadding, labelPadding)
        # A point clipped off the log axis - below its lowest decade - gets no dot.
        self.dot.setVisible(plot.contains(at))
        for item in (self.line, self.box):
            item.setVisible(True)

    def hide(self) -> None:
        for item in (self.line, self.dot, self.box):
            item.setVisible(False)

    def isVisible(self) -> bool:
        return self.line.isVisible()

    def text(self) -> str:
        return self.label.text()
