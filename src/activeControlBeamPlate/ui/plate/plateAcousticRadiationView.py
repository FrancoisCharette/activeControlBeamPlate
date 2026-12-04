"""The Acoustic Radiation tab under Plate > Active Control: volume displacement control.

A popup chooses the plate - Table 5.3's, clamped on all four edges (Figures
7.1 and 7.2), or the one on Configuration > Parameters over the band and
terms on Actuation - each with a primary actuator exciting it and a secondary
one controlling it, and the group below (PlateControlBox) graphs its modal
radiation efficiencies and the sound power it radiates before and after
control.

It is handed the configured plate and its actuation by Active Control
(`setInputs`); for Table 5.3's plate they are not used. The radiated power
takes a few seconds, so nothing is worked out until the tab is shown.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QComboBox, QFormLayout, QFrame, QScrollArea, QVBoxLayout, QWidget

from activeControlBeamPlate.models.plateActiveControl import ControlPlate, PlateControlChoice
from activeControlBeamPlate.services import plateActiveControlService
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.ui.plate.plateControlBox import PlateControlBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView


class PlateAcousticRadiationView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.choice = plateActiveControlService.loadChoice()
        self.plateInputs: PlateInputs | None = None
        self.plateProblems: list[str] = []
        self.pending = True  # nothing worked out yet

        content = QWidget()
        layout = QVBoxLayout(content)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.plateBox = QComboBox()
        self.plateBox.setObjectName("controlPlateBox")
        for index, plate in enumerate(ControlPlate):
            self.plateBox.addItem(plate.label, plate)
            self.plateBox.setItemData(index, plate.help, Qt.ItemDataRole.ToolTipRole)
        self.plateBox.setCurrentIndex(self.plateBox.findData(self.choice.plate))
        form.addRow("Plate", self.plateBox)
        layout.addLayout(form)
        self.controlBox = PlateControlBox()
        layout.addWidget(self.controlBox, 1)
        self.plateBox.currentIndexChanged.connect(self.onPlateChosen)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def setInputs(self, inputs: PlateInputs, problems: list[str]) -> None:
        """The configured plate, or how it is driven, changed."""
        self.plateInputs, self.plateProblems = inputs, problems
        if self.choice.plate is ControlPlate.configured:
            self.request()

    def request(self) -> None:
        configured = self.choice.plate is ControlPlate.configured
        if configured and self.plateInputs is None:
            return  # handed over by Active Control in a moment
        if not self.isVisible():
            self.pending = True
            return
        self.pending = False
        inputs = plateActiveControlService.ControlInputs(self.choice.plate, self.plateInputs)
        self.controlBox.request(inputs, self.plateProblems if configured else [])

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self.pending:
            self.request()

    def onPlateChosen(self, index: int) -> None:
        self.choice = PlateControlChoice(self.plateBox.itemData(index))
        plateActiveControlService.saveChoice(self.choice)
        self.controlBox.clearGraph()
        self.request()
