"""Checks and keeps how the plate is driven (Plate > Actuation).

Kept in the settings file under "plateActuation/", so the actuator, the
voltage, the band and the terms are there the next time the app starts.
"""

from __future__ import annotations

import logging
from dataclasses import replace

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.services import settingsService
from activeControlBeamPlate.services.beamActuationService import frequencyCount

logger = logging.getLogger(__name__)

settingsGroup = "plateActuation"
numberFields = ("voltageAmplitude", "frequencyStart", "frequencyEnd", "frequencyStep")
termFields = ("xTerms", "yTerms")
# Legendre polynomials stay well conditioned far past these; the limit is the
# time - (P·Q)³ to find the modes, 24 × 24 taking a few seconds.
termLimits = {"xTerms": (2, 24), "yTerms": (2, 24)}
# Fewer than the beam's million: each frequency carries P·Q coefficients.
maximumFrequencies = 200_000


def problemsWith(actuation: PlateActuation) -> list[str]:
    """Each way the actuation cannot be used; empty if none."""
    problems: list[str] = []
    if actuation.voltageAmplitude <= 0:
        problems.append("The voltage amplitude must be greater than zero.")
    if actuation.frequencyStep <= 0:
        problems.append("The frequency step must be greater than zero.")
    if actuation.frequencyEnd <= actuation.frequencyStart:
        problems.append("The end of the frequency band must be above its start.")
    elif frequencyCount(actuation) > maximumFrequencies:
        problems.append(
            f"The band holds {frequencyCount(actuation):,} frequencies; use a larger step "
            f"(at most {maximumFrequencies:,})."
        )
    for field, axis in (("xTerms", "x"), ("yTerms", "y")):
        low, high = termLimits[field]
        if not low <= getattr(actuation, field) <= high:
            problems.append(f"The number of terms along {axis} must be from {low} to {high}.")
    return problems


def loadActuation() -> PlateActuation:
    """The actuation last saved, with the default for anything missing or unreadable."""
    settings = settingsService.openSettings()
    actuation = PlateActuation()
    name = settings.value(f"{settingsGroup}/actuator")
    if name is not None:
        try:
            actuation = replace(actuation, actuator=DrivenActuator[str(name)])
        except KeyError:
            logger.warning("Ignoring unknown saved plate actuator: %r", name)
    for field, kind in [(field, float) for field in numberFields] + [
        (field, int) for field in termFields
    ]:
        value = settings.value(f"{settingsGroup}/{field}")
        if value is None:
            continue
        try:
            actuation = replace(actuation, **{field: kind(float(value))})
        except (TypeError, ValueError):
            logger.warning("Ignoring unreadable saved plate %s: %r", field, value)
    return actuation


def saveActuation(actuation: PlateActuation) -> None:
    values: dict[str, object] = {f"{settingsGroup}/actuator": actuation.actuator.name}
    values.update({
        f"{settingsGroup}/{field}": getattr(actuation, field)
        for field in numberFields + termFields
    })
    settingsService.writeValues(values)
