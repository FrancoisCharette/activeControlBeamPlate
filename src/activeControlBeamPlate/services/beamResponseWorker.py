"""Works out the beam's response off the interface thread.

Thousands of linear solves take a fraction of a second for the thesis's beam,
but a wide band or many terms takes longer, and the window must not freeze
while someone types.

What it works out is `compute(inputs)`: the mean square velocity
(computeResponse) unless told otherwise - the sensor's response
(beamSensingService.computeSensing) is solved the same way. The result has an
`isFinite()` that says whether it can be drawn.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import numpy as np
from PySide6.QtCore import QThread, Signal

from activeControlBeamPlate.services.beamResponseService import BeamInputs, computeResponse
from activeControlBeamPlate.services.shapedSensorService import ShapedSensorError

logger = logging.getLogger(__name__)


class BeamResponseWorker(QThread):
    # What compute returned (a BeamResponse, say), when it is worked out.
    computed = Signal(object)
    # Why it could not be, in a sentence.
    failed = Signal(str)

    def __init__(
        self,
        inputs: BeamInputs,
        compute: Callable[[BeamInputs], object] = computeResponse,
        parent: object | None = None,
    ) -> None:
        super().__init__(parent)
        self.inputs = inputs
        self.compute = compute

    def run(self) -> None:
        try:
            response = self.compute(self.inputs)
        except ShapedSensorError as error:
            # No shaped sensor for this beam; the message says why and what to change.
            self.failed.emit(str(error))
            return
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
        if not response.isFinite():
            self.failed.emit(
                "The response came out with values that are not numbers; check the "
                "parameters, or use fewer polynomial terms."
            )
            return
        self.computed.emit(response)
