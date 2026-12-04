"""A group whose graph is worked out from the beam as the tabs describe it.

The working out is WorkBox's: off the interface thread, a moment after the
last change, and not at all while a value it depends on has a problem. What
a beam's groups add is how they name the polynomial terms of Beam >
Actuation. The mean square velocity (BeamResponseBox), the sensor's response
(BeamSensingBox) and the Active Control groups are beam work boxes.
"""

from __future__ import annotations

from activeControlBeamPlate.ui.widgets.workBox import WorkBox


class BeamWorkBox(WorkBox):
    def termsText(self) -> str:
        actuation = self.inputs.actuation if self.inputs else None
        if actuation is None:
            return ""
        return f"P = {actuation.axialTerms}, Q = {actuation.transverseTerms}"
