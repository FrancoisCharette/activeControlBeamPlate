"""A cursor for a chart: a vertical line, a dot on each curve and a label with the values.

It is drawn inside the chart, over the plot, at one x - the chart decides
which - and kept inside the plot area: the label sits beside the first
curve's dot and moves to the other side when it would run past the plot's
edge. Its colours are the chart's: the line in the ink, each dot in its
curve's colour, the label on the page's colour.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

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
    def __init__(self, chart: QChart, series: Sequence[QXYSeries]) -> None:
        self.chart = chart
        self.series = list(series)
        self.line = QGraphicsLineItem(chart)
        self.dots = [QGraphicsEllipseItem(chart) for _ in self.series]
        self.dot = self.dots[0]  # the first curve's, beside which the label sits
        self.box = QGraphicsRectItem(chart)
        self.label = QGraphicsSimpleTextItem(self.box)
        for item in (self.line, *self.dots, self.box):
            item.setZValue(aboveEverything)
        self.hide()

    def setColours(self, ink: QColor, page: QColor, accents: Sequence[QColor]) -> None:
        """The line and label in the ink on the page; each curve's dot in its own colour."""
        linePen = QPen(QColor(ink.red(), ink.green(), ink.blue(), 140))
        linePen.setStyle(Qt.PenStyle.DashLine)
        linePen.setWidthF(1.0)
        self.line.setPen(linePen)
        for dot, accent in zip(self.dots, accents, strict=True):
            dot.setPen(QPen(page, 1.5))
            dot.setBrush(QBrush(accent))
        self.box.setPen(QPen(QColor(ink.red(), ink.green(), ink.blue(), 110), 1.0))
        self.box.setBrush(QBrush(QColor(page.red(), page.green(), page.blue(), 235)))
        self.label.setBrush(QBrush(ink))

    def showAt(self, x: float, ys: Sequence[float], text: str) -> None:
        """Mark each curve's point (x, y), in the series' values, and label them `text`."""
        plot = self.chart.plotArea()
        points = [self.chart.mapToPosition(QPointF(x, y), series)
                  for series, y in zip(self.series, ys, strict=True)]
        # Beside the first curve drawn: a curve left out (NaN) has no point.
        at = next((point for point, y in zip(points, ys, strict=True) if math.isfinite(y)),
                  self.chart.mapToPosition(QPointF(x, 0.0), self.series[0]))
        self.line.setLine(at.x(), plot.top(), at.x(), plot.bottom())
        for dot, point in zip(self.dots, points, strict=True):
            dot.setRect(QRectF(point.x() - dotRadius, point.y() - dotRadius,
                               2 * dotRadius, 2 * dotRadius))
            # A point clipped off the log axis - below its lowest decade - gets no dot.
            dot.setVisible(math.isfinite(point.y()) and plot.contains(point))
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
        for item in (self.line, self.box):
            item.setVisible(True)

    def hide(self) -> None:
        for item in (self.line, *self.dots, self.box):
            item.setVisible(False)

    def isVisible(self) -> bool:
        return self.line.isVisible()

    def text(self) -> str:
        return self.label.text()
