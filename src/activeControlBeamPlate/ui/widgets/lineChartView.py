"""A line graph, its axes logarithmic or linear, in the window's own colours.

Logarithmic for responses over a frequency band, which span many decades -
the thesis plots them this way (Figures 2.8 and 2.12); linear for shapes
along the beam (Figures 3.3 to 3.6). The first curve is drawn in the
tabs' accent, the axes and text in the palette's ink, on no background of its
own, and all of it is redone when the palette changes, so Help > Theme
reaches the graph.

A graph of several curves names them in a legend and tells them apart twice,
by colour and by line - solid, dotted, dashed, as the thesis draws them - so
no one needs the colours to read it. An `outline` is the exception: its curves
are the edges of one shape, a PVDF strip's (Figure 6.4), drawn alike and
not named. The colours after the accent are a pair
per theme, checked to stay apart for colour-blind readers.

The colours come from the application's palette, not the widget's, and follow
the application's paletteChanged, as the tabs do (tabStyling): a widget deep
inside styled tab controls is not always handed the new palette, and the
graph was left drawing a dark theme's grid on a light page.

Moving the mouse over the plot shows a cursor (ChartCursor) at the x of the
curves nearest the pointer, labelled with their values by `readout`; it goes
when the pointer leaves the plot.

A logarithmic vertical axis labels every decade while there is room, and
every second one when its decades are packed too close for their labels -
Qt would otherwise print each as "...", as Figure 4.3's twelve did in half a
tab.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from PySide6.QtCharts import (
    QAbstractAxis,
    QCategoryAxis,
    QChart,
    QChartView,
    QLineSeries,
    QLogValueAxis,
    QValueAxis,
)
from PySide6.QtCore import QEvent, QMargins, QPointF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QMouseEvent, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget

from activeControlBeamPlate.ui.tabTheme import accentFor
from activeControlBeamPlate.ui.widgets.chartCursor import ChartCursor
from activeControlBeamPlate.ui.widgets.tabStyling import blend

# The most decades the vertical axis spans below the curves' highest point.
maximumDecades = 8
# The least room, in label heights, between a logarithmic axis's labels.
labelSpacing = 1.4
# The colours after the accent's, (light page, dark page): orange, aqua, yellow and
# magenta, each apart from the one before it for colour-blind readers in both themes.
otherColours = (
    ("#eb6834", "#d95926"), ("#1baf7a", "#199e70"), ("#eda100", "#c98500"),
    ("#e87ba4", "#d55181"),
)
lineStyles = (
    Qt.PenStyle.SolidLine, Qt.PenStyle.DotLine, Qt.PenStyle.DashLine, Qt.PenStyle.DashDotLine,
    Qt.PenStyle.DashDotDotLine,
)
maximumCurves = 1 + len(otherColours)


def niceStep(rough: float) -> float:
    """The round number - 1, 2, 2.5 or 5 times a power of ten - nearest above `rough`."""
    if rough <= 0:
        return 1.0
    power = 10.0 ** math.floor(math.log10(rough))
    return next(step * power for step in (1, 2, 2.5, 5, 10) if step * power >= rough)


def labelFormatFor(step: float) -> str:
    """A printf format showing ticks `step` apart with no more decimals than they need."""
    decimals = max(0, -math.floor(math.log10(step) + 1e-9)) if step > 0 else 0
    if step * 10**decimals % 1 > 1e-6:  # 2.5, 0.25: one more
        decimals += 1
    return f"%.{decimals}f"


def linearLabel(count: int, step: float) -> str:
    """The label of the tick `count` steps from zero: plain, or like 4e-08 for tiny steps."""
    value = count * step
    if not 1e-3 <= step < 1e5:  # deflections of 1e-8 m: 0.00000004 would not fit
        return "0" if count == 0 else f"{value:.3g}"
    decimals = int(labelFormatFor(step)[2:-1])
    return f"{round(value, decimals) + 0.0:.{decimals}f}"


def plainReadout(x: float, *ys: float) -> str:
    return f"x = {x:g}\n" + "\n".join(f"y = {y:.3e}" for y in ys)


def curveColours(page: QColor) -> list[QColor]:
    """Each curve's colour on this page: the accent, then the other pair's shade for it."""
    dark = page.lightnessF() < 0.5
    return [QColor(accentFor(page))] + [QColor(pair[1] if dark else pair[0])
                                        for pair in otherColours]


class LineChartView(QChartView):
    def __init__(
        self,
        xTitle: str,
        yTitle: str,
        readout: Callable[..., str] = plainReadout,
        curveNames: Sequence[str] = ("",),
        logarithmic: bool = True,
        title: str = "",
        logarithmicX: bool = False,
        decades: int = maximumDecades,
        parent: QWidget | None = None,
        outline: bool = False,
    ) -> None:
        """`readout(x, y1, y2, ...)` labels the cursor; `curveNames` are the legend's.

        `logarithmic` is the vertical axis's scale, `logarithmicX` the horizontal one's
        (Figure 4.2's non-dimensional frequency); `decades` the most a logarithmic
        vertical axis spans; `outline`, the curves are one shape's edges. Axis titles and
        `title` may hold HTML, for sub- and superscripts.
        """
        if not 1 <= len(curveNames) <= maximumCurves:
            raise ValueError(f"A graph draws 1 to {maximumCurves} curves.")
        chart = QChart()
        self.outline = outline
        chart.legend().setVisible(len(curveNames) > 1 and not outline)
        chart.legend().setAlignment(Qt.AlignmentFlag.AlignTop)
        chart.setBackgroundVisible(False)
        chart.setPlotAreaBackgroundVisible(False)
        chart.setMargins(QMargins(4, 4, 4, 4))
        if title:
            chart.setTitle(title)
        super().__init__(chart, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setMinimumHeight(320)
        self.setStyleSheet("background: transparent;")

        self.logarithmicX = logarithmicX
        self.decades = decades
        self.xAxis: QAbstractAxis
        if logarithmicX:
            self.xAxis = QLogValueAxis()
            self.xAxis.setBase(10.0)
            self.xAxis.setLabelFormat("%g")
            self.xAxis.setMinorTickCount(8)
        else:
            self.xAxis = QValueAxis()
            self.xAxis.setLabelFormat("%.0f")
            self.xAxis.setTickCount(9)
        self.xAxis.setTitleText(xTitle)
        self.logarithmic = logarithmic
        self.yAxis: QAbstractAxis
        if logarithmic:
            self.yAxis = QLogValueAxis()
            self.yAxis.setBase(10.0)
            self.yAxis.setLabelFormat("%.0e")
        else:
            # Labelled here rather than by Qt, which adds its ticks up from the
            # lowest and can print the zero it lands near as "-0.0".
            self.yAxis = QCategoryAxis()
            self.yAxis.setLabelsPosition(QCategoryAxis.AxisLabelsPosition.AxisLabelsPositionOnValue)
        self.yAxis.setTitleText(yTitle)
        chart.addAxis(self.xAxis, Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(self.yAxis, Qt.AlignmentFlag.AlignLeft)
        self.seriesList: list[QLineSeries] = []
        for name in curveNames:
            series = QLineSeries()
            series.setName(name)
            chart.addSeries(series)
            series.attachAxis(self.xAxis)
            series.attachAxis(self.yAxis)
            self.seriesList.append(series)
        self.series = self.seriesList[0]
        chart.plotAreaChanged.connect(self.fitLogLabels)
        # The curves as drawn, for the cursor to find points on: x, and one row per curve.
        self.xValues = np.empty(0)
        self.yValues = np.empty((len(curveNames), 0))
        self.readValues = self.yValues  # as given, for the cursor to read
        self.readout = readout
        self.cursor = ChartCursor(chart, self.seriesList)
        self.viewport().setMouseTracking(True)
        self.applyPalette()
        application = QApplication.instance()
        if application is not None:
            application.paletteChanged.connect(self.applyPalette)

    def setCurve(self, x: np.ndarray, y: np.ndarray) -> None:
        """Draw y against x, for a graph of one curve."""
        self.setCurves(x, [y])

    def setCurves(self, x: np.ndarray, ys: Sequence[np.ndarray | None]) -> None:
        """Draw each y against x; a y of None is a curve left out, legend and all.

        A log axis cannot show zero: there, a value of zero or less is drawn along
        the axis's bottom - as the thesis draws the volume displacement control
        leaves, Figure 4.6 - and the cursor still reads it as it is. A curve left
        out reads as NaN, which the readout is handed and the cursor gives no dot.
        """
        x = np.asarray(x, dtype=float)
        if len(ys) != len(self.seriesList):
            raise ValueError(f"This graph draws {len(self.seriesList)} curves, not {len(ys)}.")
        if x.size == 0 or all(y is None for y in ys):
            self.clear()
            return
        shown = [y is not None for y in ys]
        values = np.array([np.full(x.size, np.nan) if y is None else np.asarray(y, dtype=float)
                           for y in ys])
        drawn = values[shown]
        if self.logarithmic:
            positive = drawn[drawn > 0]
            self.setLogRange(positive if positive.size else np.array([1e-30]))
            rows = np.where(np.isnan(values) | (values > 0), values, self.yAxis.min())
        else:
            self.setLinearRange(drawn)
            rows = values
        for series, row, isShown in zip(self.seriesList, rows, shown, strict=True):
            if isShown:
                series.replaceNp(x, row)
            else:
                series.clear()
            self.showSeries(series, isShown)
        self.xValues, self.yValues, self.readValues = x, rows, values
        self.cursor.hide()  # it marked points of the curves just replaced
        if self.logarithmicX:
            # From a whole decade, as Figure 4.2 is drawn, to the curves' end: a decade
            # rounded up past it would be mostly empty.
            low, high = float(x[x > 0].min()), float(x.max())
            self.xAxis.setRange(10.0 ** math.floor(math.log10(low)), high)
        else:
            start, end = float(x[0]), float(x[-1]) if x[-1] > x[0] else float(x[0]) + 1.0
            self.xAxis.setRange(start, end)
            # Ticks on round numbers - 0, 400, 800 - whatever the band starts at.
            self.xAxis.setTickType(QValueAxis.TickType.TicksDynamic)
            self.xAxis.setTickAnchor(0.0)
            xStep = niceStep((end - start) / 8)
            self.xAxis.setTickInterval(xStep)
            self.xAxis.setLabelFormat(labelFormatFor(xStep))

    def setLogRange(self, rows: np.ndarray) -> None:
        # Whole decades, as the thesis's figures are drawn, and no more of them
        # than Figure 2.8 shows: near 0 Hz the velocity falls towards nothing,
        # and following it down would squash the resonances into a strip.
        highDecade = math.ceil(math.log10(float(rows.max())))
        lowDecade = max(math.floor(math.log10(float(rows.min()))), highDecade - self.decades)
        self.yAxis.setRange(10.0**lowDecade, 10.0 ** max(highDecade, lowDecade + 1))
        self.fitLogLabels()

    def fitLogLabels(self, *_args: object) -> None:
        """Label every decade if they fit, else every second one (base 100)."""
        if not self.logarithmic:
            return
        decades = math.log10(self.yAxis.max() / self.yAxis.min())
        height = self.chart().plotArea().height()
        if decades <= 0 or height <= 0:
            return
        lineHeight = QFontMetricsF(self.yAxis.labelsFont()).height()
        base = 10.0 if height / decades >= labelSpacing * lineHeight else 100.0
        if self.yAxis.base() != base:
            self.yAxis.setBase(base)

    def setLinearRange(self, rows: np.ndarray) -> None:
        """From a round number below the curves to one above, with ticks on round numbers."""
        low, high = float(rows.min()), float(rows.max())
        if high - low <= 1e-12 * max(abs(low), abs(high), 1e-300):
            low, high = low - max(abs(low), 1.0) / 2, high + max(abs(high), 1.0) / 2
        step = niceStep((high - low) / 6)
        first, last = math.floor(low / step), math.ceil(high / step)
        axis = self.yAxis
        for label in axis.categoriesLabels():
            axis.remove(label)
        axis.setStartValue(first * step)
        for count in range(first, last + 1):
            axis.append(linearLabel(count, step), count * step)
        axis.setRange(first * step, last * step)

    def showSeries(self, series: QLineSeries, shown: bool) -> None:
        series.setVisible(shown)
        for marker in self.chart().legend().markers(series):
            marker.setVisible(shown)
        self.chart().legend().setVisible(
            not self.outline and sum(other.isVisible() for other in self.seriesList) > 1)

    def shownNames(self) -> list[str]:
        """The names of the curves drawn, as the legend lists them."""
        return [series.name() for series in self.seriesList if series.isVisible()]

    def tickLabels(self) -> list[str]:
        """The vertical axis's labels, bottom to top, when it is linear."""
        return [] if self.logarithmic else list(self.yAxis.categoriesLabels())

    def clear(self) -> None:
        for series in self.seriesList:
            series.clear()
        self.xValues = np.empty(0)
        self.yValues = np.empty((len(self.seriesList), 0))
        self.readValues = self.yValues
        self.cursor.hide()

    def pointCount(self) -> int:
        return self.series.count()

    # ---------------------------------------------------------- cursor ----

    def moveCursorTo(self, position: QPointF) -> bool:
        """Show the cursor at the curves' points nearest `position` (in the view) along x.

        Returns whether it is shown: not off the plot, and not with no curve.
        """
        if self.xValues.size == 0:
            self.cursor.hide()
            return False
        chart = self.chart()
        inChart = chart.mapFromScene(self.mapToScene(position.toPoint()))
        if not chart.plotArea().contains(inChart):
            self.cursor.hide()
            return False
        wanted = chart.mapToValue(inChart, self.series).x()
        index = int(np.searchsorted(self.xValues, wanted))
        index = min(max(index, 1), self.xValues.size - 1) if self.xValues.size > 1 else 0
        if index > 0 and abs(self.xValues[index - 1] - wanted) <= abs(self.xValues[index] - wanted):
            index -= 1
        x = float(self.xValues[index])
        ys = [float(value) for value in self.yValues[:, index]]
        read = [float(value) for value in self.readValues[:, index]]
        self.cursor.showAt(x, ys, self.readout(x, *read))
        return True

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.moveCursorTo(event.position())
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self.cursor.hide()
        super().leaveEvent(event)

    # ---------------------------------------------------------- colours ----

    def applyPalette(self, *_args: object) -> None:
        application = QApplication.instance()
        palette = application.palette() if application is not None else self.palette()
        page = palette.color(QPalette.ColorRole.Window)
        ink = palette.color(QPalette.ColorRole.WindowText)
        colours = curveColours(page)[: len(self.seriesList)]
        styles = lineStyles
        if self.outline:
            colours = colours[:1] * len(self.seriesList)
            styles = lineStyles[:1] * len(self.seriesList)
        for series, colour, style in zip(self.seriesList, colours, styles, strict=False):
            pen = QPen(colour)
            pen.setWidthF(1.6)
            pen.setStyle(style)
            series.setPen(pen)
        self.cursor.setColours(ink, page, colours)
        self.chart().legend().setLabelColor(ink)
        self.chart().setTitleBrush(ink)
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
