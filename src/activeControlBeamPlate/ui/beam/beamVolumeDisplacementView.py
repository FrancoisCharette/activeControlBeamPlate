"""The Volume Displacement Output tab under Beam > Sensing, in two tabs.

Shaped PVDF Sensor is the sensor shaped to measure the beam's volume
displacement, and how it filters each mode's strain (Figures 3.3 to 3.6);
PVDF Sensor Output, what it puts out, is still to come. Each is a view of its
own in this folder.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamPvdfSensorOutputView import BeamPvdfSensorOutputView
from activeControlBeamPlate.ui.beam.beamShapedPvdfSensorView import BeamShapedPvdfSensorView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamVolumeDisplacementView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.shapedSensorView = BeamShapedPvdfSensorView()
        self.sensorOutputView = BeamPvdfSensorOutputView()
        self.addPage("Shaped PVDF Sensor", self.shapedSensorView)
        self.addPage("PVDF Sensor Output", self.sensorOutputView)

    def setInputs(self, inputs: BeamInputs, problems: list[str]) -> None:
        """The beam, or its actuation, changed: pass it on to the tabs that use it."""
        self.shapedSensorView.setInputs(inputs, problems)
