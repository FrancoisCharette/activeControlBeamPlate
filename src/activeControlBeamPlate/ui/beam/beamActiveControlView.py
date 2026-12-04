"""The Active Control tab under Beam: volume displacement control (chapter 4), in two tabs.

Acoustic Radiation is the sound the beam radiates before and after control,
and why it changes, over a band (Figures 4.2 to 4.6); Side View, the beam's
deflection and the pressure over it at one frequency (Figures 4.17 to 4.22).
Each is a view of its own in this folder.

Beam hands this tab the beam and its actuation (`setInputs`), from the
Actuation tab, and it passes them on to the tabs that need them.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamAcousticRadiationView import BeamAcousticRadiationView
from activeControlBeamPlate.ui.beam.beamSideView import BeamSideView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamActiveControlView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.acousticRadiationView = BeamAcousticRadiationView()
        self.sideView = BeamSideView()
        self.addPage("Acoustic Radiation", self.acousticRadiationView)
        self.addPage("Side View", self.sideView)

    def setInputs(self, inputs: BeamInputs, problems: list[str] | None = None) -> None:
        """The beam, or its actuation, changed: pass it on to the tabs that use it."""
        self.acousticRadiationView.setInputs(inputs, problems)
        self.sideView.setInputs(inputs, problems)
