"""The Surface Strains tab under Beam > Sensing: the voltage of the sensor of Figure 2.1.

The sensor itself - its length, thickness, position and material - is on
Configuration > Parameters, and how the beam is driven is on Actuation. This
tab shows the sensor's response to both: its voltage over the frequency band,
split into the strains of the axial and the transverse displacement
(BeamSensingBox, as Figure 2.12).

It is handed the beam and its actuation by Sensing (`setInputs`), from the
Actuation tab, which already follows Configuration > Parameters.
"""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamSensingBox import BeamSensingBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView


class BeamSurfaceStrainsView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        content = QWidget()
        layout = QVBoxLayout(content)
        self.sensingBox = BeamSensingBox()
        layout.addWidget(self.sensingBox, 1)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def setInputs(self, inputs: BeamInputs, problems: list[str]) -> None:
        """The beam, or its actuation, changed: work the curves out again."""
        self.sensingBox.request(inputs, problems)
