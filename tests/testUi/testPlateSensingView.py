"""Tests for Plate > Sensing: Schematic (Figure 6.3) and Volume Displacement."""

from __future__ import annotations

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from activeControlBeamPlate import appConfig
from activeControlBeamPlate.ui.plate.plateSensingView import PlateSensingView
from activeControlBeamPlate.ui.plate.plateSensorSchematicView import PlateSensorSchematicView
from activeControlBeamPlate.ui.plate.plateView import PlateView
from activeControlBeamPlate.ui.plate.plateVolumeDisplacementView import (
    PlateVolumeDisplacementView,
)
from activeControlBeamPlate.ui.widgets.figureView import FigureView
from activeControlBeamPlate.ui.widgets.fullWidthTabWidget import FullWidthTabWidget
from activeControlBeamPlate.ui.widgets.scaledImageView import ScaledImageView


def newSensing(qtbot) -> tuple[PlateView, PlateSensingView]:
    """The plate too: a view whose parent is gone is deleted with it."""
    plate = PlateView()
    qtbot.addWidget(plate)
    return plate, plate.sensingView


def testItHasSchematicThenVolumeDisplacement(qtbot) -> None:
    plate, sensing = newSensing(qtbot)

    assert sensing.pageTitles() == ["Schematic", "Volume Displacement"]
    assert isinstance(sensing.schematicView, PlateSensorSchematicView)
    assert isinstance(sensing.volumeDisplacementView, PlateVolumeDisplacementView)
    assert sensing.tabs.currentWidget() is sensing.schematicView
    assert isinstance(sensing.tabs, FullWidthTabWidget)
    assert not sensing.emptyLabel.isVisibleTo(sensing)


def testTheFigureShipsWithTheApp() -> None:
    """Print resolution, and a figure of its own rather than Figure 5.1."""
    pixmap = QPixmap(str(appConfig.plateSensorSchematicImage))

    assert not pixmap.isNull()
    assert pixmap.width() >= 3000
    # The plate in plan only, a little wider than tall.
    assert 1.2 < pixmap.width() / pixmap.height() < 1.5
    assert appConfig.plateSensorSchematicImage != appConfig.plateSchematicImage


def testSchematicShowsFigure63WithItsSymbolsAndAKeyToTheFrenchLabels(qtbot) -> None:
    plate, sensing = newSensing(qtbot)
    view = sensing.schematicView

    assert isinstance(view, FigureView)
    assert isinstance(view.figure, ScaledImageView)
    assert view.figure.followsPalette
    assert view.captionLabel.text() == "Figure 6.3: Typical configuration of the PVDF strips"
    for symbol in ("y<sub>ct</sub>", "x<sub>ct</sub>", "2μ<sub>x</sub>", "2μ<sub>y</sub>",
                   "2μ<sub>x</sub>F̂(x) wide at x (eq. 6.11)",
                   "2μ<sub>y</sub>F̂(y) at y (eq. 6.17)"):
        assert symbol in view.symbolLabel.text()
    assert not view.symbolLabel.isHidden()
    for french, english in (("Plaque", "plate"), ("Bandes de film PVDF", "PVDF film strips")):
        assert f"{french}: {english}" in view.keyLabel.text()


def testAFigureWithoutSymbolsShowsNoSymbolKey(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)

    assert plate.configurationView.schematicView.symbolLabel.isHidden()


def testAMissingImageSaysWhereItShouldBe(qtbot, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(appConfig, "plateSensorSchematicImage", tmp_path / "gone.png")

    view = PlateSensorSchematicView()
    qtbot.addWidget(view)

    assert isinstance(view.figure, QLabel)
    assert "gone.png" in view.figure.text()


def testVolumeDisplacementSaysItIsStillEmpty(qtbot) -> None:
    plate, sensing = newSensing(qtbot)
    plate.show()
    plate.tabs.setCurrentWidget(sensing)
    sensing.tabs.setCurrentWidget(sensing.volumeDisplacementView)

    label = sensing.volumeDisplacementView.emptyLabel
    assert label.isVisible()
    assert "volume displacement" in label.text().lower()


def testTheOpenTabIsPartOfTheWindowsState(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.sensingView.tabs.setCurrentWidget(plate.sensingView.volumeDisplacementView)
    saved = plate.openTabs()

    reopened = PlateView()
    qtbot.addWidget(reopened)
    reopened.restoreOpenTabs(saved)

    sensing = reopened.sensingView
    assert sensing.tabs.currentWidget() is sensing.volumeDisplacementView
