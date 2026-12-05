"""The Structure Views tab under Plate > Active Control: the plate at one frequency.

Popups choose the plate - Table 5.3's clamped one, the plate of the thesis's
section 7.5, or the one on Configuration > Parameters with the terms on
Actuation - and the frequency; Thesis Example jumps to one of the frequencies
of Figures 7.16 to 7.31. The group below (PlateStructureViewBox) shows the
levels, the pressure over a half circle and the displacement maps, before and
after control.

It is handed the configured plate and its actuation by Active Control
(`setInputs`); for Table 5.3's plate they are not used. Nothing is worked out
until the tab is shown.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from activeControlBeamPlate.models.plateActiveControl import ControlPlate
from activeControlBeamPlate.models.plateStructureView import (
    PlateStructureChoice,
    exampleConfiguration,
    plateExampleAt,
    plateExamples,
)
from activeControlBeamPlate.services import plateStructureViewService
from activeControlBeamPlate.services.plateActiveControlService import ControlInputs
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.ui.plate.plateStructureViewBox import PlateStructureViewBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView

noExample = "None"


class PlateStructureViewsView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.choice = plateStructureViewService.loadChoice()
        self.plateInputs: PlateInputs | None = None
        self.plateProblems: list[str] = []
        self.pending = True  # nothing worked out yet

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addLayout(self.buildForm())
        self.structureBox = PlateStructureViewBox(self.choice.plate, self.choice.frequency)
        layout.addWidget(self.structureBox, 1)
        self.showChoice()
        self.plateBox.currentIndexChanged.connect(self.onChanged)
        self.frequencyBox.valueChanged.connect(self.onChanged)
        self.exampleBox.activated.connect(self.onExampleChosen)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def buildForm(self) -> QFormLayout:
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.plateBox = QComboBox()
        self.plateBox.setObjectName("structureViewPlateBox")
        for index, plate in enumerate(ControlPlate):
            self.plateBox.addItem(plate.label.split(" (")[0], plate)
            self.plateBox.setItemData(index, plate.help, Qt.ItemDataRole.ToolTipRole)
        self.frequencyBox = QDoubleSpinBox()
        self.frequencyBox.setObjectName("structureViewFrequencyBox")
        self.frequencyBox.setRange(plateStructureViewService.lowestFrequency,
                                   plateStructureViewService.highestFrequency)
        self.frequencyBox.setDecimals(1)
        self.frequencyBox.setSuffix(" Hz")
        self.frequencyBox.setKeyboardTracking(False)  # 419 typed is not 4, then 41
        self.exampleBox = QComboBox()
        self.exampleBox.setObjectName("structureViewExampleBox")
        self.exampleBox.addItem(noExample, None)
        for example in plateExamples:
            self.exampleBox.addItem(example.label, example)
        form.addRow("Plate", self.plateBox)
        form.addRow("Frequency", self.frequencyBox)
        form.addRow("Thesis Example", self.exampleBox)
        return form

    def showChoice(self) -> None:
        """Set the popups to the choice, without taking it as a new one."""
        boxes = (self.plateBox, self.frequencyBox, self.exampleBox)
        for box in boxes:
            box.blockSignals(True)
        self.plateBox.setCurrentIndex(self.plateBox.findData(self.choice.plate))
        self.frequencyBox.setValue(self.choice.frequency)
        example = plateExampleAt(self.choice.plate, self.choice.frequency)
        self.exampleBox.setCurrentIndex(self.exampleBox.findText(example.label) if example else 0)
        for box in boxes:
            box.blockSignals(False)

    def choose(self, choice: PlateStructureChoice) -> None:
        self.choice = choice
        plateStructureViewService.saveChoice(choice)
        self.showChoice()
        self.structureBox.setChoice(choice.plate, choice.frequency)
        self.structureBox.clearGraph()
        self.request()

    def onChanged(self, *_args: object) -> None:
        self.choose(PlateStructureChoice(self.plateBox.currentData(), self.frequencyBox.value()))

    def onExampleChosen(self, index: int) -> None:
        example = self.exampleBox.itemData(index)
        if example is not None:
            self.choose(PlateStructureChoice(exampleConfiguration, example.frequency))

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
        inputs = ControlInputs(self.choice.plate, self.plateInputs)
        self.structureBox.request(inputs, self.plateProblems if configured else [])

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self.pending:
            self.request()
