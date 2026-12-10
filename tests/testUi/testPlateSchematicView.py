"""Tests for the Plate > Configuration > Schematic tab: Figure 5.1, and Figure 6.6 under it."""

from __future__ import annotations

import numpy as np
import pytest
from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QImage, QPalette, QPixmap
from PySide6.QtWidgets import QLabel

from activeControlBeamPlate import appConfig
from activeControlBeamPlate.ui.plate.plateConfigurationView import PlateConfigurationView
from activeControlBeamPlate.ui.plate.plateSchematicView import PlateSchematicView
from activeControlBeamPlate.ui.plate.plateSetupFigureView import PlateSetupFigureView
from activeControlBeamPlate.ui.widgets.figureView import FigureView
from activeControlBeamPlate.ui.widgets.scaledImageView import ScaledImageView


def testTheFigureShipsWithTheApp() -> None:
    """Print resolution, and a figure of its own rather than the beam's."""
    pixmap = QPixmap(str(appConfig.plateSchematicImage))

    assert not pixmap.isNull()
    assert pixmap.width() >= 3000
    # A wide drawing: the plate in plan and its section A-A side by side.
    assert 2.5 < pixmap.width() / pixmap.height() < 3.5
    assert appConfig.plateSchematicImage != appConfig.beamSchematicImage


def testItShowsFigure51WithItsCaptionAndAKeyToTheFrenchLabels(qtbot) -> None:
    view = PlateSchematicView()
    qtbot.addWidget(view)

    assert isinstance(view, FigureView)
    assert isinstance(view.figure, ScaledImageView)
    assert view.captionLabel.text() == (
        "Figure 5.1: Diagram of the plate-actuator configuration considered"
    )
    for french, english in (
        ("Plaque", "plate"),
        ("Actionneur", "actuator"),
        ("Conditions limites", "boundary conditions"),
        ("Coupe A-A", "section A-A"),
    ):
        assert f"{french}: {english}" in view.keyLabel.text()


def testItIsTheSchematicTabOfThePlateConfiguration(qtbot) -> None:
    configuration = PlateConfigurationView()
    qtbot.addWidget(configuration)

    assert isinstance(configuration.schematicView, PlateSchematicView)
    assert configuration.tabs.widget(1) is configuration.schematicView


def testItFollowsTheThemeLikeTheBeamFigure(qtbot) -> None:
    """Lines in the text colour, no paper of its own; a new palette re-inks it."""
    view = PlateSchematicView()
    qtbot.addWidget(view)
    source = QImage(str(appConfig.plateSchematicImage)).convertToFormat(
        QImage.Format.Format_Grayscale8
    )
    y = source.height() // 2
    lineX = next(x for x in range(source.width()) if source.pixelColor(x, y).value() < 40)
    point = QPoint(lineX, y)

    image = view.figure.pixmap.toImage()
    assert image.pixelColor(0, 0).alpha() == 0
    ink = view.figure.palette().color(QPalette.ColorRole.WindowText)
    assert image.pixelColor(point).rgb() == ink.rgb()

    palette = QPalette(view.figure.palette())
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#12ab34"))
    view.figure.setPalette(palette)

    assert view.figure.pixmap.toImage().pixelColor(point).rgb() == QColor("#12ab34").rgb()


def testAMissingImageSaysWhereItShouldBe(qtbot, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(appConfig, "plateSchematicImage", tmp_path / "gone.png")

    view = PlateSchematicView()
    qtbot.addWidget(view)

    assert isinstance(view.figure, QLabel)
    assert "gone.png" in view.figure.text()


# ---------------------------------------------------------------- Figure 6.6 ----

setupImages = ("plateSetupFrontDiagramImage", "plateSetupFrontPhotoImage",
               "plateSetupBackDiagramImage", "plateSetupBackPhotoImage")


@pytest.mark.parametrize("setting", setupImages)
def testFigure66PicturesShipWithTheApp(setting: str) -> None:
    pixmap = QPixmap(str(getattr(appConfig, setting)))

    assert not pixmap.isNull()
    if "Diagram" in setting:
        assert pixmap.height() >= 1500  # 600 dpi, as the other figures
        assert 0.8 < pixmap.width() / pixmap.height() < 1.0
    else:
        assert 1.2 < pixmap.width() / pixmap.height() < 1.35  # the thesis's scans


def testFigure66IsUnderFigure51(qtbot) -> None:
    """Figure 5.1 at the top, with its caption and key; Figure 6.6 at the bottom."""
    view = PlateSchematicView()
    qtbot.addWidget(view)
    view.resize(1400, 820)
    view.show()

    assert isinstance(view.setupFigure, PlateSetupFigureView)
    assert view.figure.geometry().top() < view.keyLabel.geometry().bottom()
    assert view.keyLabel.geometry().bottom() < view.setupFigure.geometry().top()
    assert view.setupFigure.geometry().bottom() <= view.height()
    # Both figures get room: neither is squeezed to a strip.
    assert view.figure.height() > 200
    assert view.setupFigure.images[0].height() > 150


def testFigure66SitsFrontAndBackSideBySide(qtbot) -> None:
    """The thesis stacks (a) above (b); here they share one row, all four equally tall."""
    view = PlateSetupFigureView()
    qtbot.addWidget(view)
    view.resize(1400, 400)
    view.show()

    images = view.images
    assert all(isinstance(image, ScaledImageView) for image in images)
    tops = {image.geometry().top() for image in images}
    assert len(tops) == 1
    lefts = [image.geometry().left() for image in images]
    assert lefts == sorted(lefts)
    drawnHeights = [image.imageRect().height() for image in images]
    assert max(drawnHeights) - min(drawnHeights) <= 0.15 * max(drawnHeights)
    assert [label.text() for label in view.pictureLabels] == [
        "Diagram", "Photo", "Diagram", "Photo"]
    assert [label.text() for label in view.sectionLabels] == [
        "(a) Front of the plate", "(b) Back of the plate"]
    assert view.sectionLabels[0].geometry().right() < view.sectionLabels[1].geometry().left()


def testFigure66HasItsCaptionAndAKeyToTheFrenchLabels(qtbot) -> None:
    view = PlateSetupFigureView()
    qtbot.addWidget(view)

    assert view.captionLabel.text() == (
        "Figure 6.6: Diagrams and photos of the experimental setup of the clamped plate"
    )
    for french, english in (
        ("Actionneur primaire", "primary actuator"),
        ("Actionneur secondaire", "secondary actuator"),
        ("Plaque", "plate"),
    ):
        assert f"{french}: {english}" in view.keyLabel.text()
    assert "PVDF //X, //Y" in view.keyLabel.text()


def testFigure66DiagramsFollowTheThemeAndPhotosDoNot(qtbot) -> None:
    view = PlateSetupFigureView()
    qtbot.addWidget(view)

    diagrams, photos = view.images[0::2], view.images[1::2]
    assert all(image.followsPalette for image in diagrams)
    assert not any(image.followsPalette for image in photos)
    # A diagram's paper is transparent; a photo is opaque to its corner.
    assert diagrams[0].pixmap.toImage().pixelColor(0, 0).alpha() == 0
    assert photos[0].pixmap.toImage().pixelColor(0, 0).alpha() == 255


def testAMissingFigure66PictureSaysWhereItShouldBe(qtbot, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(appConfig, "plateSetupBackPhotoImage", tmp_path / "gone.png")

    view = PlateSetupFigureView()
    qtbot.addWidget(view)

    assert isinstance(view.images[3], QLabel)
    assert "gone.png" in view.images[3].text()
    assert all(isinstance(image, ScaledImageView) for image in view.images[:3])


def thirds(setting: str) -> tuple[float, float]:
    """Mean brightness of the photo's top and bottom thirds, across its middle half."""
    image = QImage(str(getattr(appConfig, setting))).convertToFormat(
        QImage.Format.Format_Grayscale8)
    rows = np.frombuffer(image.constBits(), dtype=np.uint8).reshape(
        image.height(), image.bytesPerLine())[:, : image.width()]
    middle = rows[:, image.width() // 4: 3 * image.width() // 4].astype(float)
    third = image.height() // 3
    return middle[:third].mean(), middle[-third:].mean()


def testFigure66PhotosAreTheRightWayUp() -> None:
    """The PDF stores both photos upside down and flips them only where it places them.

    Taken as stored, they came out upside down. The back of the plate has its
    white ledge along the bottom of the opening; the front has the light wall
    behind the top of the frame and the dark base below it.
    """
    backTop, backBottom = thirds("plateSetupBackPhotoImage")
    frontTop, frontBottom = thirds("plateSetupFrontPhotoImage")

    assert backBottom > backTop + 20
    assert frontTop > frontBottom + 8
