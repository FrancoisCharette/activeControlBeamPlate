"""The Schematic tab under Plate > Configuration: Figures 5.1 and 6.6 of the thesis.

Figure 5.1, on top, is the plate system of chapter 5 - a rectangular plate
held at its edges by distributed springs, with one actuator at (X_a, Y_a) - in
plan and in section A-A, where the actuator shows as a pair of
piezoceramics, one on each face. It has no sensor: the thesis adds the
plate's PVDF strips in chapter 6, and Plate > Sensing > Schematic shows them
(Figure 6.3). How it is shown is in FigureView.

Under it, Figure 6.6: the clamped plate the experiments were done on, front
and back, as diagrams and photos (PlateSetupFigureView).
"""

from __future__ import annotations

from PySide6.QtWidgets import QSizePolicy, QWidget

from activeControlBeamPlate import appConfig
from activeControlBeamPlate.ui.plate.plateSetupFigureView import PlateSetupFigureView
from activeControlBeamPlate.ui.widgets.figureView import FigureView

caption = "Figure 5.1: Diagram of the plate-actuator configuration considered"
# The figure is the original drawing, so its labels are in French.
labelKey = (
    "Plaque: plate  ·  Actionneur: actuator  ·  Conditions limites: boundary conditions"
    "  ·  Coupe A-A: section A-A"
)
# How the height is shared. Figure 5.1 is about 2.9 times as wide as it is
# tall, Figure 6.6's row of pictures about 4.4, so at one width the pictures
# want heights of about 3 : 2 - and Figure 6.6's share also holds its four rows
# of labels under them, so even shares come closest to that.
figure51Stretch, figure66Stretch = 1, 1
figureGap = 18  # px between Figure 5.1's key and Figure 6.6


class PlateSchematicView(FigureView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(appConfig.plateSchematicImage, caption, labelKey, parent)
        self.setupFigure = PlateSetupFigureView(self)
        layout = self.layout()
        layout.addSpacing(figureGap)
        layout.addWidget(self.setupFigure, figure66Stretch)
        layout.setStretchFactor(self.figure, figure51Stretch)
        # Like Figure 6.6's pictures: the height is shared by the stretch alone,
        # not first handed out by each figure's natural size.
        self.figure.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
