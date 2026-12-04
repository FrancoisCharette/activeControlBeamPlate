"""The Acoustic Radiation tab under Beam > Active Control: volume displacement control.

A popup chooses the beam - Table 3.2's simply supported one (Figures 4.2 to
4.6) or Table 3.4's clamped-free one (Figures 4.7 to 4.11), each with a
primary actuator exciting it and a secondary one controlling it - and the
group below (BeamActiveControlBox) graphs its modal radiation efficiencies,
and the sound power it radiates, its radiation efficiency, its mean square
velocity and its volume displacement before and after control.

It is handed the beam and its actuation by Beam (`setInputs`), from the
Actuation tab; only the band and the polynomial terms are used. The radiated
power takes a few seconds, so nothing is worked out until the tab is shown -
both it and Active Control around it.
"""

from __future__ import annotations

from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QComboBox, QFormLayout, QFrame, QScrollArea, QVBoxLayout, QWidget

from activeControlBeamPlate.models.activeControl import ActiveControlChoice, ControlBeam
from activeControlBeamPlate.services import activeControlService
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamActiveControlBox import BeamActiveControlBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView


class BeamAcousticRadiationView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.choice = activeControlService.loadChoice()
        self.inputs: BeamInputs | None = None
        self.pending = False  # inputs arrived while the tab was hidden

        content = QWidget()
        layout = QVBoxLayout(content)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.beamBox = QComboBox()
        self.beamBox.setObjectName("controlBeamBox")
        for beam in ControlBeam:
            self.beamBox.addItem(beam.label, beam)
        self.beamBox.setCurrentIndex(self.beamBox.findData(self.choice.beam))
        form.addRow("Beam", self.beamBox)
        layout.addLayout(form)
        self.controlBox = BeamActiveControlBox(self.choice.beam)
        layout.addWidget(self.controlBox, 1)
        self.beamBox.currentIndexChanged.connect(self.onBeamChosen)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def setInputs(self, inputs: BeamInputs, _problems: list[str] | None = None) -> None:
        """The actuation changed: work the curves out again if the band or terms did."""
        old = self.inputs
        self.inputs = inputs
        if old is not None and sameBandAndTerms(old, inputs):
            return
        self.request()

    def request(self) -> None:
        if self.inputs is None:
            return
        if not self.isVisible():
            self.pending = True
            return
        self.pending = False
        self.controlBox.request(self.inputs, activeControlService.problemsWith(self.inputs))

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self.pending:
            self.request()

    def onBeamChosen(self, index: int) -> None:
        self.choice = ActiveControlChoice(self.beamBox.itemData(index))
        activeControlService.saveChoice(self.choice)
        self.controlBox.setBeam(self.choice.beam)
        self.controlBox.clearGraph()
        self.request()


def sameBandAndTerms(old: BeamInputs, new: BeamInputs) -> bool:
    """Whether nothing this tab uses changed: the thesis's beams are its own."""
    fields = ("frequencyStart", "frequencyEnd", "frequencyStep", "axialTerms",
              "transverseTerms")
    return all(getattr(old.actuation, field) == getattr(new.actuation, field)
               for field in fields)
