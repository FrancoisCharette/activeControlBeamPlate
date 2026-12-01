"""Works out the beam's response off the interface thread.

Thousands of linear solves take a fraction of a second for the thesis's beam,
but a wide band or many terms takes longer, and the window must not freeze
while someone types.
"""

from __future__ import annotations

import logging

import numpy as np
from PySide6.QtCore import QThread, Signal

from activeControlBeamPlate.services.beamResponseService import BeamInputs, computeResponse

logger = logging.getLogger(__name__)


class BeamResponseWorker(QThread):
    # The BeamResponse, when it is worked out.
    computed = Signal(object)
    # Why it could not be, in a sentence.
    failed = Signal(str)

    def __init__(self, inputs: BeamInputs, parent: object | None = None) -> None:
        super().__init__(parent)
        self.inputs = inputs

    def run(self) -> None:
        try:
            response = computeResponse(self.inputs)
        except np.linalg.LinAlgError as error:
            # Equation 2.29 had no single solution at some frequency: an undamped
            # system driven exactly at a natural frequency, say.
            logger.warning("Beam response not solvable: %s", error)
            self.failed.emit(
                "Equation 2.29 has no single solution at a frequency of the band - an "
                "undamped beam driven exactly at a natural frequency does that. Give the "
                "beam some damping (the imaginary part of its Young's modulus) or move the "
                "band."
            )
            return
        if not np.all(np.isfinite(response.meanSquareVelocity)):
            self.failed.emit(
                "The response came out with values that are not numbers; check the "
                "parameters, or use fewer polynomial terms."
            )
            return
        self.computed.emit(response)
