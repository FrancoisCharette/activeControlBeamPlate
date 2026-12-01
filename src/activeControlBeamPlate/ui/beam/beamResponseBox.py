"""The Mean Square Velocity group at the bottom of Beam > Actuation (Figure 2.8).

The beam's transverse mean square velocity, eq. 2.30, over the frequency band,
on a logarithmic scale as the thesis draws it - worked out from everything the
Configuration and Actuation tabs hold, by solving eq. 2.29 with polynomials
(acpaModel), each time any of it changes.

The working out happens off the interface thread (BeamResponseWorker), a
moment after the last change, so typing a number is not held up by it; a
change made while it runs is worked out next. Nothing is worked out while a
value on either tab has a problem - the curve would be of a beam that cannot
exist.

The number of polynomial terms, P and Q, sits here because it only matters to
this curve; it is kept with the rest of the actuation.

Moving the mouse along the curve shows a cursor with the frequency and the
mean square velocity at that point (LogChartView).
"""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QGroupBox, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from activeControlBeamPlate.services.beamActuationService import termLimits
from activeControlBeamPlate.services.beamResponseService import BeamInputs, BeamResponse
from activeControlBeamPlate.services.beamResponseWorker import BeamResponseWorker
from activeControlBeamPlate.ui.widgets.logChartView import LogChartView

problemColour = "#d64545"
# How long after the last change the curve is worked out again, in ms.
settleDelay = 250
# Workers still running, held here rather than by the group that started them:
# Qt aborts the program if a running thread is destroyed, and a group can be
# closed while its worker runs. Each one leaves this set when it finishes.
runningWorkers: set[BeamResponseWorker] = set()
caption = (
    "Transverse mean square velocity ⟨ẇ²⟩ of the beam, eq. 2.30, for the voltage above - "
    "as Figure 2.8 of the thesis shows it for the free-free beam of Table 2.2. At 1 V it "
    "reads as the thesis's (m²/s²)/V²."
)


def responseReadout(frequency: float, velocity: float) -> str:
    """The cursor's label: where on the curve it is, in the graph's own units."""
    return f"{frequency:g} Hz\n⟨ẇ²⟩ = {velocity:.3e} (m/s)²"


termsTip = (
    "The polynomials (2x/L)^p of eqs. 2.26-2.27: P for the axial displacement, Q for the "
    "transverse. About twice as many as there are modes in the band; the thesis used 6 and 18."
)


class BeamResponseBox(QGroupBox):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Mean Square Velocity", parent)
        layout = QVBoxLayout(self)

        termsRow = QHBoxLayout()
        self.termInputs: dict[str, QSpinBox] = {}
        for field, label in (("axialTerms", "Axial Terms, P"),
                             ("transverseTerms", "Transverse Terms, Q")):
            spinBox = QSpinBox()
            spinBox.setObjectName(f"{field}Input")
            spinBox.setRange(*termLimits[field])
            spinBox.setToolTip(termsTip)
            spinBox.setKeyboardTracking(False)
            name = QLabel(label)
            name.setBuddy(spinBox)
            termsRow.addWidget(name)
            termsRow.addWidget(spinBox)
            termsRow.addSpacing(16)
            self.termInputs[field] = spinBox
        termsRow.addStretch()
        layout.addLayout(termsRow)

        self.chart = LogChartView("Frequency (Hz)", "⟨ẇ²⟩ ((m/s)²)", readout=responseReadout)
        layout.addWidget(self.chart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        self.statusLabel = QLabel()
        self.statusLabel.setWordWrap(True)
        self.statusLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.statusLabel)

        self.inputs: BeamInputs | None = None
        self.worker: BeamResponseWorker | None = None
        self.again = False  # something changed while the worker ran
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(settleDelay)
        self.timer.timeout.connect(self.start)

    def request(self, inputs: BeamInputs, problems: list[str]) -> None:
        """Work the curve out for `inputs`, soon - or say why it is not worked out."""
        if problems:
            self.timer.stop()
            self.inputs = None
            self.chart.clear()
            self.showStatus(
                "The curve is not worked out while a value on this tab or on Configuration "
                "> Parameters has a problem.", problem=True,
            )
            return
        self.inputs = inputs
        self.timer.start()

    def start(self) -> None:
        if self.inputs is None:
            return
        if self.worker is not None:
            self.again = True
            return
        self.showStatus("Working out the response...")
        worker = BeamResponseWorker(self.inputs)
        runningWorkers.add(worker)
        # Methods, not lambdas: if this group is gone when the worker ends, Qt
        # drops the connection instead of calling into a deleted widget.
        worker.computed.connect(self.onComputed)
        worker.failed.connect(self.onFailed)
        worker.finished.connect(self.onWorkerFinished)
        worker.finished.connect(partial(release, worker))
        self.worker = worker
        worker.start()

    def onComputed(self, response: BeamResponse) -> None:
        if self.again:
            return  # out of date already; the next run will draw
        self.chart.setCurve(response.frequencies, response.meanSquareVelocity)
        actuation = self.inputs.actuation if self.inputs else None
        terms = f"P = {actuation.axialTerms}, Q = {actuation.transverseTerms}" if actuation else ""
        text = (
            f"Worked out at {len(response.frequencies):,} frequencies in "
            f"{response.seconds:.2f} s, with {terms} polynomial terms."
        )
        if response.leftOutZero:
            text += " 0 Hz is left out: at rest there is no velocity."
        if response.naturalFrequencies.size:
            listed = ", ".join(f"{value:.1f}" for value in response.naturalFrequencies[:12])
            more = " ..." if response.naturalFrequencies.size > 12 else ""
            text += f" Natural frequencies in the band (undamped): {listed}{more} Hz."
        self.showStatus(text)

    def onFailed(self, message: str) -> None:
        self.showStatus(message, problem=True)

    def onWorkerFinished(self) -> None:
        self.worker = None
        if self.again:
            self.again = False
            self.start()

    def showStatus(self, text: str, problem: bool = False) -> None:
        self.statusLabel.setText(text)
        self.statusLabel.setStyleSheet(f"color: {problemColour};" if problem else "")

    def waitForWork(self, milliseconds: int) -> None:
        """For closing: a thread left running into interpreter shutdown crashes the exit."""
        self.timer.stop()
        if self.worker is not None:
            self.worker.wait(milliseconds)


def release(worker: BeamResponseWorker) -> None:
    """A finished worker: no longer held, and deleted when Qt is ready."""
    runningWorkers.discard(worker)
    worker.deleteLater()
