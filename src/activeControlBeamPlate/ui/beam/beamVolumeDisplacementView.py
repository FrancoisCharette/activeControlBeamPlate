"""The Volume Displacement Output tab under Beam > Sensing, in two tabs.

Shaped PVDF Sensor is the sensor shaped to measure the beam's volume
displacement; PVDF Sensor Output is what it puts out. Each is a view of its
own in this folder, and both are still to come.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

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
