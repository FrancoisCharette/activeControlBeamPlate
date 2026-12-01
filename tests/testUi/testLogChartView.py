"""Tests for the logarithmic line graph."""

from __future__ import annotations

import numpy as np
from PySide6.QtGui import QColor, QPalette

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
