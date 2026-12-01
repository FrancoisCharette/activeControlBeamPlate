"""A line graph with a logarithmic vertical axis, in the window's own colours.

For responses over a frequency band, which span many decades - the thesis
plots them this way (Figure 2.8). The curve is drawn in the tabs' accent,
the axes and text in the palette's ink, on no background of its own, and all
of it is redone when the palette changes, so Help > Theme reaches the graph.

The colours come from the application's palette, not the widget's, and follow
the application's paletteChanged, as the tabs do (tabStyling): a widget deep
inside styled tab controls is not always handed the new palette, and the
graph was left drawing a dark theme's grid on a light page.
"""

from __future__ import annotations

import math

import numpy as np
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QLogValueAxis, QValueAxis
from PySide6.QtCore import QEvent, QMargins, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget

from activeControlBeamPlate.ui.tabTheme import accentFor
from activeControlBeamPlate.ui.widgets.tabStyling import blend

# The most decades the vertical axis spans below the curve's highest point.
maximumDecades = 8


def niceStep(rough: float) -> float:
    """The round number - 1, 2, 2.5 or 5 times a power of ten - nearest above `rough`."""
    if rough <= 0:
        return 1.0
    power = 10.0 ** math.floor(math.log10(rough))
    return next(step * power for step in (1, 2, 2.5, 5, 10) if step * power >= rough)


class LogChartView(QChartView):
    def __init__(self, xTitle: str, yTitle: str, parent: QWidget | None = None) -> None:
        chart = QChart()
        chart.legend().hide()
        chart.setBackgroundVisible(False)
        chart.setPlotAreaBackgroundVisible(False)
        chart.setMargins(QMargins(4, 4, 4, 4))
        super().__init__(chart, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setMinimumHeight(320)
        self.setStyleSheet("background: transparent;")

        self.series = QLineSeries()
        chart.addSeries(self.series)
        self.xAxis = QValueAxis()
        self.xAxis.setTitleText(xTitle)
        self.xAxis.setLabelFormat("%.0f")
        self.xAxis.setTickCount(9)
        self.yAxis = QLogValueAxis()
        self.yAxis.setTitleText(yTitle)
        self.yAxis.setBase(10.0)
        self.yAxis.setLabelFormat("%.0e")
        chart.addAxis(self.xAxis, Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(self.yAxis, Qt.AlignmentFlag.AlignLeft)
        self.series.attachAxis(self.xAxis)
        self.series.attachAxis(self.yAxis)
        self.applyPalette()
        application = QApplication.instance()
        if application is not None:
            application.paletteChanged.connect(self.applyPalette)

    def setCurve(self, x: np.ndarray, y: np.ndarray) -> None:
        """Draw y against x; y is kept above zero, which a log axis cannot show."""
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        if x.size == 0:
            self.clear()
            return
        positive = y[y > 0]
        floor = positive.min() if positive.size else 1e-30
        y = np.where(y > 0, y, floor)
        self.series.replaceNp(x, y)
        start, end = float(x[0]), float(x[-1]) if x[-1] > x[0] else float(x[0]) + 1.0
        self.xAxis.setRange(start, end)
        # Ticks on round numbers - 0, 400, 800 - whatever the band starts at.
        self.xAxis.setTickType(QValueAxis.TickType.TicksDynamic)
        self.xAxis.setTickAnchor(0.0)
        self.xAxis.setTickInterval(niceStep((end - start) / 8))
        # Whole decades, as the thesis's figures are drawn, and no more of them
        # than Figure 2.8 shows: near 0 Hz the velocity falls towards nothing,
        # and following it down would squash the resonances into a strip.
        highDecade = math.ceil(math.log10(float(y.max())))
        lowDecade = max(math.floor(math.log10(float(y.min()))), highDecade - maximumDecades)
        self.yAxis.setRange(10.0**lowDecade, 10.0 ** max(highDecade, lowDecade + 1))

    def clear(self) -> None:
        self.series.clear()

    def pointCount(self) -> int:
        return self.series.count()

    def applyPalette(self, *_args: object) -> None:
        application = QApplication.instance()
        palette = application.palette() if application is not None else self.palette()
        page = palette.color(QPalette.ColorRole.Window)
        ink = palette.color(QPalette.ColorRole.WindowText)
        pen = QPen(QColor(accentFor(page)))
        pen.setWidthF(1.6)
        self.series.setPen(pen)
        grid = blend(page, ink, 0.18)
        for axis in (self.xAxis, self.yAxis):
            axis.setLabelsColor(ink)
            axis.setTitleBrush(ink)
            axis.setLinePenColor(blend(page, ink, 0.45))
            axis.setGridLineColor(grid)
            axis.setMinorGridLineColor(blend(page, ink, 0.09))

    def changeEvent(self, event: QEvent) -> None:
        # The new palette is in place by the time this arrives.
        if event.type() == QEvent.Type.PaletteChange:
            self.applyPalette()
        super().changeEvent(event)
