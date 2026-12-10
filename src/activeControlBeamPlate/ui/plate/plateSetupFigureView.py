"""Figure 6.6 of the thesis: the clamped plate of the experiments, front and back.

The thesis stacks its two halves - (a) the front of the plate, with the PVDF
strip along x, and (b) the back, with the strip along y - one above the other,
each a diagram beside a photo. Here they sit side by side, four pictures in
one row, so the figure fits as a band under Figure 5.1 on Plate >
Configuration > Schematic.

The diagrams are line art and follow the theme, as the other figures do; the
photos are drawn as they are. Each column gets a share of the width in
proportion to its picture's own width at a common height, so all four come out
equally tall. The thesis's "schéma" and "photo" are written in English under
each picture; the French labels inside the diagrams are keyed under the
caption.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette, QPixmap
from PySide6.QtWidgets import QGridLayout, QLabel, QSizePolicy, QWidget

from activeControlBeamPlate import appConfig
from activeControlBeamPlate.ui.widgets.scaledImageView import ScaledImageView

logger = logging.getLogger(__name__)

caption = "Figure 6.6: Diagrams and photos of the experimental setup of the clamped plate"
labelKey = (
    "Actionneur primaire: primary actuator  ·  Actionneur secondaire: secondary actuator"
    "  ·  Plaque: plate  ·  PVDF //X, //Y: PVDF strip along x, along y"
)
sections = ("(a) Front of the plate", "(b) Back of the plate")
gapColumnWidth = 24  # px between the two halves


def pictures() -> list[tuple[Path, str, bool]]:
    """Each picture left to right: its file, what it is, and whether it is line art."""
    return [
        (appConfig.plateSetupFrontDiagramImage, "Diagram", True),
        (appConfig.plateSetupFrontPhotoImage, "Photo", False),
        (appConfig.plateSetupBackDiagramImage, "Diagram", True),
        (appConfig.plateSetupBackPhotoImage, "Photo", False),
    ]


def centred(text: str, parent: QWidget) -> QLabel:
    label = QLabel(text, parent)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setWordWrap(True)
    return label


class PlateSetupFigureView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        self.images: list[QWidget] = []
        self.pictureLabels: list[QLabel] = []
        for index, (path, kind, lineArt) in enumerate(pictures()):
            column = index + index // 2  # a gap column between the halves
            image = self.pictureWidget(path, lineArt)
            grid.addWidget(image, 0, column)
            label = centred(kind, self)
            label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
            grid.addWidget(label, 1, column)
            grid.setColumnStretch(column, self.widthShare(image))
            self.images.append(image)
            self.pictureLabels.append(label)
        grid.setColumnMinimumWidth(2, gapColumnWidth)
        self.sectionLabels = [centred(text, self) for text in sections]
        grid.addWidget(self.sectionLabels[0], 2, 0, 1, 2)
        grid.addWidget(self.sectionLabels[1], 2, 3, 1, 2)
        self.captionLabel = centred(caption, self)
        grid.addWidget(self.captionLabel, 3, 0, 1, 5)
        self.keyLabel = centred(labelKey, self)
        self.keyLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        grid.addWidget(self.keyLabel, 4, 0, 1, 5)
        grid.setRowStretch(0, 1)

    def pictureWidget(self, path: Path, lineArt: bool) -> QWidget:
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            # In place, as FigureView does: the page has nothing else to show there.
            logger.warning("Figure 6.6 picture not found at %s", path)
            missing = centred(f"Not found:\n{path}", self)
            missing.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            return missing
        image = ScaledImageView(pixmap, followsPalette=lineArt)
        image.setMinimumSize(80, 60)
        # Its natural height at full size would leave Figure 5.1 above it no
        # room: the height comes from PlateSchematicView's stretch instead.
        image.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        image.setToolTip(labelKey if lineArt else "Photo from the thesis")
        return image

    @staticmethod
    def widthShare(image: QWidget) -> int:
        """Width over height, in hundredths: the column's share of the row."""
        if isinstance(image, ScaledImageView):
            return round(100 / image.aspectRatio())
        return 100
