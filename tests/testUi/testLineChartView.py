"""Tests for the logarithmic line graph."""

from __future__ import annotations

import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPalette
from PySide6.QtWidgets import QApplication

from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView, niceStep


def newChart(qtbot) -> LineChartView:
    chart = LineChartView("Frequency (Hz)", "Value")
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


def testDecadesTooCloseForTheirLabelsAreLabelledEveryOtherOne(qtbot, qapp) -> None:
    """Twelve decades in a short graph: Qt would print each label as "...".

    It turns on the labels' real font size, which the offscreen plugin does not
    report, so this skips there and runs under a plain `pytest`."""
    if qapp.platformName() == "offscreen":
        pytest.skip("the offscreen platform does not measure text as Windows does")
    chart = LineChartView("Frequency (Hz)", "Value", decades=12)
    qtbot.addWidget(chart)
    chart.resize(500, 320)
    chart.show()
    chart.setCurve(np.array([1.0, 2.0]), np.array([1e-16, 1e-4]))
    qtbot.waitUntil(lambda: chart.yAxis.base() == 100.0)

    chart.resize(500, 1000)

    qtbot.waitUntil(lambda: chart.yAxis.base() == 10.0)


def testOnALogAxisZerosAreDrawnAlongTheBottomAndReadAsZeros(qtbot) -> None:
    """As Figure 4.6 draws the volume displacement control leaves."""
    chart = LineChartView("Frequency (Hz)", "Value", curveNames=("Before", "After"),
                          readout=lambda x, *ys: " ".join(f"{y:g}" for y in ys))
    qtbot.addWidget(chart)

    chart.setCurves(np.array([1.0, 2.0]), [np.array([3e-12, 2e-9]), np.zeros(2)])

    assert chart.yAxis.min() == pytest.approx(1e-12)
    after = chart.seriesList[1]
    assert [after.at(i).y() for i in range(2)] == pytest.approx([1e-12, 1e-12])
    assert list(chart.readValues[1]) == [0.0, 0.0]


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


def shownChart(qtbot) -> LineChartView:
    """A chart on screen with a curve: x = 1..100, y = 1e-9 x²."""
    chart = newChart(qtbot)
    chart.resize(800, 400)
    chart.show()
    qtbot.waitExposed(chart)
    x = np.arange(1.0, 101.0)
    chart.setCurve(x, 1e-9 * x**2)
    return chart


def viewPointAt(chart: LineChartView, x: float, y: float) -> QPoint:
    inChart = chart.chart().mapToPosition(QPointF(x, y), chart.series)
    return chart.mapFromScene(chart.chart().mapToScene(inChart))


def moveMouse(chart: LineChartView, point: QPoint) -> None:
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


def threeCurves(qtbot) -> LineChartView:
    chart = LineChartView("Frequency (Hz)", "Value", curveNames=("Total", "Axial", "Transverse"))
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


# --------------------------------------------------------- linear axis ----


def testALinearGraphKeepsNegativeValuesAndLabelsZeroAsZero(qtbot) -> None:
    """Figure 3.3's strain is all below zero; a log axis would have lost it."""
    chart = LineChartView("Position x (mm)", "Strain", logarithmic=False)
    qtbot.addWidget(chart)
    x = np.linspace(-147.5, 147.5, 101)

    chart.setCurve(x, -6.4 * np.cos(np.pi * x / 295.0))

    assert chart.yValues.min() == pytest.approx(-6.4)
    assert chart.yAxis.min() == -8 and chart.yAxis.max() == 0
    assert chart.tickLabels() == ["-8", "-6", "-4", "-2", "0"]


def testLinearTicksHaveTheDecimalsTheyNeed(qtbot) -> None:
    chart = LineChartView("x", "y", logarithmic=False)
    qtbot.addWidget(chart)

    chart.setCurve(np.arange(3.0), np.array([-0.05, -0.02, 0.0]))

    assert chart.tickLabels() == ["-0.05", "-0.04", "-0.03", "-0.02", "-0.01", "0.00"]
