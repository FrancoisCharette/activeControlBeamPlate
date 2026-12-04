"""The Active Control tab under Beam: volume displacement control (chapter 4), in two tabs.

Acoustic Radiation is the sound the beam radiates before and after control,
and why it changes (Figures 4.2 to 4.6); Side View has no content yet, and
says so. Each is a view of its own in this folder.

Beam hands this tab the beam and its actuation (`setInputs`), from the
Actuation tab, and it passes them on to the tabs that need them.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamAcousticRadiationView import BeamAcousticRadiationView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamActiveControlView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.acousticRadiationView = BeamAcousticRadiationView()
        self.sideView = TabbedView(emptyText="No side view of the beam has been added yet.")
        self.addPage("Acoustic Radiation", self.acousticRadiationView)
        self.addPage("Side View", self.sideView)

    def setInputs(self, inputs: BeamInputs, problems: list[str] | None = None) -> None:
        """The beam, or its actuation, changed: pass it on to the tabs that use it."""
        self.acousticRadiationView.setInputs(inputs, problems)
