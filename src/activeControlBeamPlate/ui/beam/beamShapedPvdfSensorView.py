"""The Shaped PVDF Sensor tab under Beam > Sensing > Volume Displacement Output.

How a PVDF film cut to measure the beam's volume displacement filters each
mode's strain, as Figures 3.3 to 3.6 show it for the odd modes 1 to 7: the
mode's strain, times the sensor's shape - the filter - equals the strain the
sensor integrates. A popup above the graphs chooses the odd mode, another the
beam: the homogeneous, simply supported one of the figures, or the beam of
Configuration > Parameters with its supports, actuator and sensor.

The working out is shapedSensorService's, and quick - one eigenproblem of a
few dozen unknowns - so it is done here, each time the beam changes.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPalette
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from activeControlBeamPlate.models.shapedSensor import SensorBeam, ShapedSensorChoice
from activeControlBeamPlate.services import (
    beamGeometryService,
    beamMaterialsService,
    beamSupportsService,
    shapedSensorService,
)
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.shapedSensorService import ShapedSensor, ShapedSensorError
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView

problemColour = "#d64545"
chartHeight = 240
caption = (
    "The sensor's shape F̂(x) is its half-width along the beam, eqs. 3.16 to 3.18, widened until "
    "it touches the beam's edges; a negative width is the film turned over. Each mode's strain "
    "is drawn as the thesis draws it, in the polynomials' own variable ξ = 2x/L, which is (L/2)² "
    "times the derivative in x. The polynomial terms are those set on Actuation; only the odd "
    "modes the polynomials describe well - up to half the transverse terms - are offered."
)


def strainTitle(mode: int) -> str:
    return f"d<sup>2</sup>Ψ̂<sub>{mode}</sub>/dξ<sup>2</sup>"


def positionReadout(name: str, unit: str = "") -> object:
    def readout(position: float, value: float) -> str:
        return f"x = {position:.1f} mm\n{name} = {value:.4g}{unit}"
    return readout


class BeamShapedPvdfSensorView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.inputs: BeamInputs | None = None
        self.sensor: ShapedSensor | None = None
        self.choice: ShapedSensorChoice = shapedSensorService.loadChoice()

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addLayout(self.buildChoices())
        layout.addLayout(self.buildCharts(), 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        self.statusLabel = QLabel()
        self.statusLabel.setWordWrap(True)
        self.statusLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.statusLabel)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def buildChoices(self) -> QFormLayout:
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.beamBox = QComboBox()
        self.beamBox.setObjectName("sensorBeamBox")
        for beam in SensorBeam:
            self.beamBox.addItem(beam.label, beam)
        self.beamBox.setCurrentIndex(list(SensorBeam).index(self.choice.beam))
        self.beamBox.currentIndexChanged.connect(self.onBeamChosen)
        self.modeBox = QComboBox()
        self.modeBox.setObjectName("oddModeBox")
        self.modeBox.setMinimumWidth(180)
        self.modeBox.currentIndexChanged.connect(self.onModeChosen)
        form.addRow("Beam", self.beamBox)
        form.addRow("Odd Mode", self.modeBox)
        return form

    def buildCharts(self) -> QGridLayout:
        self.strainChart = LineChartView(
            "Position x (mm)", strainTitle(1), readout=positionReadout("Strain"),
            logarithmic=False, title="Strain of the Mode",
        )
        self.shapeChart = LineChartView(
            "Position x (mm)", "F̂(x) (m)", readout=positionReadout("F̂", " m"),
            logarithmic=False, title="Sensor Shape (Filter)",
        )
        self.filteredChart = LineChartView(
            "Position x (mm)", strainTitle(1) + " × F̂(x)",
            readout=positionReadout("Filtered"), logarithmic=False,
            title="Filtered Strain (What the Sensor Integrates)",
        )
        for chart in (self.strainChart, self.shapeChart, self.filteredChart):
            chart.setMinimumHeight(chartHeight)
        grid = QGridLayout()
        grid.addWidget(self.strainChart, 0, 0)
        grid.addWidget(operatorLabel("×"), 0, 1)
        grid.addWidget(self.shapeChart, 0, 2)
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        bottom.addWidget(operatorLabel("="))
        bottom.addWidget(self.filteredChart, 4)
        bottom.addStretch(1)
        grid.addLayout(bottom, 1, 0, 1, 3)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(2, 1)
        return grid

    # --------------------------------------------------------- inputs ----

    def setInputs(self, inputs: BeamInputs, _problems: list[str] | None = None) -> None:
        """The beam changed on Configuration > Parameters, or the terms on Actuation."""
        if self.inputs is not None and sameBeam(self.inputs, inputs):
            return
        self.inputs = inputs
        self.workOut()

    def workOut(self) -> None:
        inputs = self.inputs
        if inputs is None:
            return
        problems = (beamGeometryService.problemsWith(inputs.geometry)
                    + beamMaterialsService.problemsWith(inputs.materials))
        if self.choice.beam is SensorBeam.configured:
            problems += beamSupportsService.problemsWith(inputs.supports)
        if problems:
            self.showNothing(
                "Nothing is worked out while a value on Configuration > Parameters has a problem."
            )
            return
        geometry, supports = shapedSensorService.sensorBeam(
            self.choice.beam, inputs.geometry, inputs.materials, inputs.supports
        )
        actuation = inputs.actuation
        try:
            self.sensor = shapedSensorService.computeShapedSensor(
                geometry, inputs.materials, supports, actuation.axialTerms,
                actuation.transverseTerms,
            )
        except ShapedSensorError as error:
            self.showNothing(str(error))
            return
        self.fillModes()
        self.statusLabel.setStyleSheet("")
        self.statusLabel.setText(
            f"Worked out with P = {actuation.axialTerms}, Q = {actuation.transverseTerms} "
            f"polynomial terms: {len(self.sensor.frequencies)} bending modes, of which the "
            f"first {self.sensor.reliableModes} are offered."
        )
        self.draw()

    def fillModes(self) -> None:
        """List the odd modes, keeping the one chosen if it is still there."""
        self.modeBox.blockSignals(True)
        self.modeBox.clear()
        for mode in self.sensor.oddModes():
            frequency = self.sensor.frequencies[mode - 1]
            self.modeBox.addItem(f"Mode {mode} ({frequency:.1f} Hz)", mode)
        modes = self.sensor.oddModes()
        mode = self.choice.mode if self.choice.mode in modes else modes[0]
        self.modeBox.setCurrentIndex(modes.index(mode))
        self.modeBox.blockSignals(False)
        self.choice = replace(self.choice, mode=mode)

    def showNothing(self, why: str) -> None:
        self.sensor = None
        for chart in (self.strainChart, self.shapeChart, self.filteredChart):
            chart.clear()
        self.modeBox.blockSignals(True)
        self.modeBox.clear()
        self.modeBox.blockSignals(False)
        self.statusLabel.setStyleSheet(f"color: {problemColour};")
        self.statusLabel.setText(why)

    def draw(self) -> None:
        if self.sensor is None:
            return
        mode = self.choice.mode
        position = self.sensor.position
        self.strainChart.yAxis.setTitleText(strainTitle(mode))
        self.filteredChart.yAxis.setTitleText(strainTitle(mode) + " × F̂(x)")
        self.strainChart.setCurve(position, self.sensor.strainOf(mode))
        self.shapeChart.setCurve(position, self.sensor.shape)
        self.filteredChart.setCurve(position, self.sensor.filteredStrainOf(mode))

    # -------------------------------------------------------- choices ----

    def onBeamChosen(self, index: int) -> None:
        self.choice = replace(self.choice, beam=self.beamBox.itemData(index))
        shapedSensorService.saveChoice(self.choice)
        self.workOut()

    def onModeChosen(self, index: int) -> None:
        if index < 0:
            return
        self.choice = replace(self.choice, mode=self.modeBox.itemData(index))
        shapedSensorService.saveChoice(self.choice)
        self.draw()


def operatorLabel(text: str) -> QLabel:
    """The × and = between the graphs, as the thesis's figures set them."""
    label = QLabel(text)
    font = QFont(label.font())
    font.setPointSizeF(font.pointSizeF() * 2.2)
    label.setFont(font)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def sameBeam(old: BeamInputs, new: BeamInputs) -> bool:
    """Whether nothing the sensor depends on changed: the voltage and band do not count."""
    return (
        old.geometry == new.geometry and old.materials == new.materials
        and old.supports == new.supports
        and old.actuation.axialTerms == new.actuation.axialTerms
        and old.actuation.transverseTerms == new.actuation.transverseTerms
    )
