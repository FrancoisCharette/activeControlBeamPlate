"""Plate > Sensing > Volume Displacement: Figure 6.4, the strips' shapes and their signal.

For the plate chosen - Table 5.3's, clamped and driven by its secondary
actuator as for Figure 6.4, or the one on the other tabs - the strips of
the sensor are shaped by eq. 6.22 (plateStripSensor), and their signal is
worked out over the band beside the plate's volume displacement, both from
the P.A.E.P. model. In the thesis that curve is measured; here it is the
model's, so the comparison is of the sensor alone.

The strips' positions, terms and width are kept in the settings file under
"plateVolumeSensor/".
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, replace

import numpy as np

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.models.plateConfiguration import (
    PlateActuator,
    PlateConfiguration,
    PlateProperties,
)
from activeControlBeamPlate.models.plateVolumeSensor import (
    PlateVolumeSensor,
    PvdfFilm,
    SensorPlate,
)
from activeControlBeamPlate.services import plateEdgeConditions, settingsService
from activeControlBeamPlate.services.paepModel import PaepModel
from activeControlBeamPlate.services.plateResponseService import PlateInputs, bandOf, blockSize
from activeControlBeamPlate.services.plateStripSensor import (
    StripGeometry,
    design,
    shapeValues,
    signalWeights,
)

logger = logging.getLogger(__name__)

settingsGroup = "plateVolumeSensor"
numberFields = ("xCentre", "yCentre", "halfWidth")
termFields = ("xShapeTerms", "yShapeTerms")
# R and S: one strip of up to six terms each, so at most the first twelve modes.
shapeTermLimits = (1, 6)
# Figure 6.4: the secondary actuator, per volt, 100 to 500 Hz.
table53Actuation = PlateActuation(
    actuator=DrivenActuator.secondary, frequencyStart=100.0, frequencyEnd=500.0,
    frequencyStep=0.5,
)
# Points along each strip's drawn shape.
shapePoints = 201


def table53Configuration() -> PlateConfiguration:
    """Table 5.3: the clamped plate of chapters 5 and 6, and its two actuators.

    Clamped by this app's recommended springs (plateEdgeConditions), as Table
    5.1's plate is simply supported; the thesis gives no stiffness for them.
    """
    plate = PlateProperties(length=500.0, width=398.0, thickness=3.15, density=2700.0,
                            youngsModulus=complex(64.5e9, 32e7), poissonRatio=0.33)
    actuator = PlateActuator(youngsModulus=complex(63e9, 0.0), ezx=14.0, dzx=210e-12)
    configuration = PlateConfiguration(
        plate=plate,
        primaryActuator=replace(actuator, positionX=-90.0, positionY=100.0),
        secondaryActuator=replace(actuator, positionX=-60.0, positionY=-50.0),
    )
    supports = configuration.supports
    for edge in plateEdgeConditions.edges:
        supports = plateEdgeConditions.withCondition(
            supports, edge, plateEdgeConditions.EdgeCondition.clamped, plate)
    return replace(configuration, supports=supports)


@dataclass(frozen=True)
class SensorInputs:
    sensor: PlateVolumeSensor
    plate: PlateInputs | None  # the configured plate and its actuation; used when chosen

    def study(self) -> PlateInputs:
        """The plate and how it is driven, for the plate chosen."""
        if self.sensor.plate is SensorPlate.table53:
            return PlateInputs(table53Configuration(), table53Actuation)
        return self.plate


@dataclass(frozen=True)
class SensorResponse:
    xPositions: np.ndarray  # mm along the strip along x, from the corner
    xShape: np.ndarray  # F̂(x)
    yPositions: np.ndarray  # mm along the strip along y
    yShape: np.ndarray  # F̂(y)
    frequencies: np.ndarray  # Hz
    signal: np.ndarray  # |q_x + q_y|, as the volume it stands for, m³
    volume: np.ndarray  # |D|, m³
    modeFrequencies: np.ndarray  # Hz, the modes the strips are shaped for
    seconds: float

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.xShape, self.yShape, self.signal, self.volume))


def problemsWith(sensor: PlateVolumeSensor, plate: PlateProperties) -> list[str]:
    """Each way the strips cannot be laid on `plate`; empty if none."""
    problems: list[str] = []
    low, high = shapeTermLimits
    for field, name in (("xShapeTerms", "R, along x"), ("yShapeTerms", "S, along y")):
        if not low <= getattr(sensor, field) <= high:
            problems.append(f"The number of shape terms {name}, must be from {low} to {high}.")
    if sensor.halfWidth <= 0:
        problems.append("The strips' widest half-width μ must be greater than zero.")
        return problems
    for centre, span, strip, axis, symbol in (
        (sensor.yCentre, plate.width, "along x", "width", "y_ct"),
        (sensor.xCentre, plate.length, "along y", "length", "x_ct"),
    ):
        if not sensor.halfWidth < centre < span - sensor.halfWidth:
            problems.append(
                f"The strip {strip} must lie on the plate: {symbol} must be more than μ "
                f"({sensor.halfWidth:g} mm) from either edge, inside its {axis} of "
                f"{span:g} mm."
            )
    return problems


def computeSensor(inputs: SensorInputs) -> SensorResponse:
    started = time.perf_counter()
    sensor, study = inputs.sensor, inputs.study()
    configuration, actuation = study.configuration, study.actuation
    model = PaepModel(configuration, actuation.xTerms, actuation.yTerms)
    geometry = StripGeometry(model, sensor, PvdfFilm())
    strips = design(geometry)
    weights = signalWeights(geometry, strips)
    frequencies, _ = bandOf(actuation)
    force = model.force(getattr(configuration, actuation.actuator.field),
                        actuation.voltageAmplitude)
    signal, volume = [], []
    for start in range(0, frequencies.size, blockSize):
        coefficients = model.coefficients(frequencies[start:start + blockSize], force)
        signal.append(np.abs(weights @ coefficients))
        volume.append(np.abs(model.volumeDisplacement(coefficients)))
    along = np.linspace(0.0, 1.0, shapePoints)
    plate = configuration.plate
    return SensorResponse(
        xPositions=along * plate.length, xShape=shapeValues(strips.xShape, along),
        yPositions=along * plate.width, yShape=shapeValues(strips.yShape, along),
        frequencies=frequencies,
        signal=np.concatenate(signal) if signal else np.empty(0),
        volume=np.concatenate(volume) if volume else np.empty(0),
        modeFrequencies=strips.modeFrequencies,
        seconds=time.perf_counter() - started,
    )


def loadSensor() -> PlateVolumeSensor:
    """The strips last saved, with Figure 6.4's value for anything missing or unreadable."""
    settings = settingsService.openSettings()
    sensor = PlateVolumeSensor()
    name = settings.value(f"{settingsGroup}/plate")
    if name is not None:
        try:
            sensor = replace(sensor, plate=SensorPlate[str(name)])
        except KeyError:
            logger.warning("Ignoring unknown saved sensor plate: %r", name)
    for field, kind in [(field, float) for field in numberFields] + [
        (field, int) for field in termFields
    ]:
        value = settings.value(f"{settingsGroup}/{field}")
        if value is None:
            continue
        try:
            sensor = replace(sensor, **{field: kind(float(value))})
        except (TypeError, ValueError):
            logger.warning("Ignoring unreadable saved sensor %s: %r", field, value)
    return sensor


def saveSensor(sensor: PlateVolumeSensor) -> None:
    values: dict[str, object] = {f"{settingsGroup}/plate": sensor.plate.name}
    values.update({f"{settingsGroup}/{field}": getattr(sensor, field)
                   for field in numberFields + termFields})
    settingsService.writeValues(values)


def plateOf(sensor: PlateVolumeSensor, configured: PlateConfiguration | None
            ) -> PlateProperties:
    """The plate the strips go on, to check them against."""
    if sensor.plate is SensorPlate.table53:
        return table53Configuration().plate
    return configured.plate
