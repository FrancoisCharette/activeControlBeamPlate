"""A group whose graph is worked out from the beam as the tabs describe it.

The working out happens off the interface thread (BeamResponseWorker), a
moment after the last change, so typing a number is not held up by it; a
change made while it runs is worked out next. Nothing is worked out while a
value it depends on has a problem - the graph would be of a beam that cannot
exist.

A subclass says what to work out (`compute`), how to draw it (`draw`), and
where the values it depends on are kept (`blockedText`); the mean square
velocity (BeamResponseBox) and the sensor's response (BeamSensingBox) are two.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QGroupBox, QLabel, QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.beamResponseWorker import BeamResponseWorker

problemColour = "#d64545"
# How long after the last change the graph is worked out again, in ms.
settleDelay = 250
# Workers still running, held here rather than by the group that started them:
# Qt aborts the program if a running thread is destroyed, and a group can be
# closed while its worker runs. Each one leaves this set when it finishes.
runningWorkers: set[BeamResponseWorker] = set()


class BeamWorkBox(QGroupBox):
    def __init__(
        self,
        title: str,
        compute: Callable[[BeamInputs], object],
        blockedText: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(title, parent)
        self.compute = compute
        self.blockedText = blockedText
        self.statusLabel = QLabel()
        self.statusLabel.setWordWrap(True)
        self.statusLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.inputs: BeamInputs | None = None
        self.worker: BeamResponseWorker | None = None
        self.again = False  # something changed while the worker ran
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(settleDelay)
        self.timer.timeout.connect(self.start)

    def request(self, inputs: BeamInputs, problems: list[str]) -> None:
        """Work the graph out for `inputs`, soon - or say why it is not worked out."""
        if problems:
            self.timer.stop()
            self.inputs = None
            self.clearGraph()
            self.showStatus(self.blockedText, problem=True)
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
        worker = BeamResponseWorker(self.inputs, self.compute)
        runningWorkers.add(worker)
        # Methods, not lambdas: if this group is gone when the worker ends, Qt
        # drops the connection instead of calling into a deleted widget.
        worker.computed.connect(self.onComputed)
        worker.failed.connect(self.onFailed)
        worker.finished.connect(self.onWorkerFinished)
        worker.finished.connect(partial(release, worker))
        self.worker = worker
        worker.start()

    def onComputed(self, result: object) -> None:
        if self.again:
            return  # out of date already; the next run will draw
        self.draw(result)

    def draw(self, result: object) -> None:
        """Show what `compute` returned. Subclasses draw it and say how it went."""
        raise NotImplementedError

    def clearGraph(self) -> None:
        """Take the graph down: it is of values that no longer stand."""
        raise NotImplementedError

    def termsText(self) -> str:
        actuation = self.inputs.actuation if self.inputs else None
        if actuation is None:
            return ""
        return f"P = {actuation.axialTerms}, Q = {actuation.transverseTerms}"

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
