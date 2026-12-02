"""Tests for the logarithmic line graph."""

from __future__ import annotations

import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPalette
from PySide6.QtWidgets import QApplication

from activeControlBeamPlate.ui.widgets.logChartView import LogChartView, niceStep


def newChart(qtbot) -> LogChartView:
    chart = LogChartView("Frequency (Hz)", "Value")
    qtbot.addWidget(chart)
    return chart


def testTicksLandOnRoundNumbers() -> None:
    assert niceStep(3199 / 8) == 500
    assert niceStep(100 / 8) == 20
    assert niceStep(7.0) == 10


def testTheCurveIsDrawnWithWholeDecades(qtbot) -> None:
    chart = newChart(qtbot)

    chart.setCurve(np.array([1.0, 2.0, 3.0]), np.array([3e-9, 2e-7, 5e-6]))

    assert chart.pointCount() == 3
    assert chart.yAxis.min() == 1e-9 and chart.yAxis.max() == 1e-5
    assert chart.xAxis.min() == 1.0 and chart.xAxis.max() == 3.0


def testNoMoreThanEightDecadesAreShown(qtbot) -> None:
    """Near 0 Hz the velocity falls towards nothing; the resonances must stay readable."""
    chart = newChart(qtbot)

    chart.setCurve(np.array([1.0, 2.0]), np.array([1e-18, 1e-4]))

    assert chart.yAxis.min() == 1e-12 and chart.yAxis.max() == 1e-4


def testZerosDoNotBreakTheLogAxis(qtbot) -> None:
    chart = newChart(qtbot)

    chart.setCurve(np.array([0.0, 1.0, 2.0]), np.array([0.0, 1e-6, 1e-5]))

    assert chart.pointCount() == 3
    assert chart.yAxis.min() > 0


def testItFollowsTheApplicationsPalette(qtbot, qapp) -> None:
    """Not its own: deep inside styled tabs a widget is not always handed the new one."""
    chart = newChart(qtbot)
    original = qapp.palette()
    try:
        palette = QPalette(original)
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#12ab34"))
        qapp.setPalette(palette)
        qtbot.wait(20)

        assert chart.xAxis.labelsColor() == QColor("#12ab34")
    finally:
        qapp.setPalette(original)


def shownChart(qtbot) -> LogChartView:
    """A chart on screen with a curve: x = 1..100, y = 1e-9 x²."""
    chart = newChart(qtbot)
    chart.resize(800, 400)
    chart.show()
    qtbot.waitExposed(chart)
    x = np.arange(1.0, 101.0)
    chart.setCurve(x, 1e-9 * x**2)
    return chart


def viewPointAt(chart: LogChartView, x: float, y: float) -> QPoint:
    inChart = chart.chart().mapToPosition(QPointF(x, y), chart.series)
    return chart.mapFromScene(chart.chart().mapToScene(inChart))


def moveMouse(chart: LogChartView, point: QPoint) -> None:
    """A real mouse-move with no button held, as the pointer sends it."""
    viewport = chart.viewport()
    event = QMouseEvent(QEvent.Type.MouseMove, QPointF(point),
                        QPointF(viewport.mapToGlobal(point)), Qt.MouseButton.NoButton,
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(viewport, event)


def testMovingTheMouseOverThePlotShowsTheCursorWithItsValues(qtbot) -> None:
    chart = shownChart(qtbot)

    moveMouse(chart, viewPointAt(chart, 50.0, 2.5e-6))

    assert chart.cursor.isVisible()
    assert chart.cursor.text() == "x = 50\ny = 2.500e-06"


def testTheCursorSnapsToTheNearestPointAlongX(qtbot) -> None:
    """Between two points, the nearer one - and at whatever height the pointer is."""
    chart = shownChart(qtbot)

    moveMouse(chart, viewPointAt(chart, 41.7, 1e-8))

    assert chart.cursor.text().startswith("x = 42\n")


def testOffThePlotThereIsNoCursor(qtbot) -> None:
    chart = shownChart(qtbot)
    moveMouse(chart, viewPointAt(chart, 50.0, 2.5e-6))

    moveMouse(chart, QPoint(2, 2))  # over the axis titles' margin, not the plot

    assert not chart.cursor.isVisible()


def testLeavingTheGraphHidesTheCursor(qtbot) -> None:
    chart = shownChart(qtbot)
    moveMouse(chart, viewPointAt(chart, 50.0, 2.5e-6))

    QApplication.sendEvent(chart, QEvent(QEvent.Type.Leave))

    assert not chart.cursor.isVisible()


def testANewCurveHidesTheOldCursor(qtbot) -> None:
    """It marked a point that is no longer drawn."""
    chart = shownChart(qtbot)
    moveMouse(chart, viewPointAt(chart, 50.0, 2.5e-6))

    chart.setCurve(np.arange(1.0, 11.0), np.ones(10))

    assert not chart.cursor.isVisible()


def testWithNoCurveThereIsNoCursor(qtbot) -> None:
    chart = shownChart(qtbot)
    point = viewPointAt(chart, 50.0, 2.5e-6)
    chart.clear()

    moveMouse(chart, point)

    assert not chart.cursor.isVisible()


def testTheLabelStaysInsideThePlotAtTheRightEdge(qtbot) -> None:
    chart = shownChart(qtbot)

    moveMouse(chart, viewPointAt(chart, 99.0, 9.8e-6))

    plot = chart.chart().plotArea()
    label = chart.cursor.box.mapRectToParent(chart.cursor.box.rect())
    assert plot.contains(label)
    # Moved to the left of the dot, not run off the side.
    assert label.right() < chart.cursor.dot.rect().center().x()


# ------------------------------------------------------ several curves ----


def threeCurves(qtbot) -> LogChartView:
    chart = LogChartView("Frequency (Hz)", "Value", curveNames=("Total", "Axial", "Transverse"))
    qtbot.addWidget(chart)
    chart.resize(800, 400)
    chart.show()
    qtbot.waitExposed(chart)
    x = np.arange(1.0, 101.0)
    chart.setCurves(x, [1e-3 * np.ones(100), 1e-4 * np.ones(100), 1e-9 * x**2])
    return chart


def testSeveralCurvesAreNamedInALegend(qtbot) -> None:
    chart = threeCurves(qtbot)

    assert chart.chart().legend().isVisible()
    assert [series.name() for series in chart.seriesList] == ["Total", "Axial", "Transverse"]


def testOneCurveHasNoLegend(qtbot) -> None:
    assert not newChart(qtbot).chart().legend().isVisible()


def testCurvesDifferByLineAsWellAsColour(qtbot) -> None:
    """Solid, dotted, dashed, as the thesis draws them: no one needs the colours."""
    chart = threeCurves(qtbot)

    styles = [series.pen().style() for series in chart.seriesList]
    colours = {series.pen().color().name() for series in chart.seriesList}
    assert styles == [Qt.PenStyle.SolidLine, Qt.PenStyle.DotLine, Qt.PenStyle.DashLine]
    assert len(colours) == 3


def testTheAxisSpansEveryCurve(qtbot) -> None:
    chart = threeCurves(qtbot)

    assert chart.yAxis.min() == 1e-9 and chart.yAxis.max() == 1e-3


def testTheCursorReadsEveryCurve(qtbot) -> None:
    chart = threeCurves(qtbot)

    moveMouse(chart, viewPointAt(chart, 50.0, 1e-3))

    assert chart.cursor.text() == "x = 50\ny = 1.000e-03\ny = 1.000e-04\ny = 2.500e-06"
    assert all(dot.isVisible() for dot in chart.cursor.dots)


def testTheWrongNumberOfCurvesIsRefused(qtbot) -> None:
    chart = threeCurves(qtbot)

    with pytest.raises(ValueError):
        chart.setCurve(np.arange(3.0), np.ones(3))
