"""Tests for the volume displacement sensor's shape and the modes' strains (Figures 3.3-3.6)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.models.shapedSensor import SensorBeam, ShapedSensorChoice
from activeControlBeamPlate.services import shapedSensorService
from activeControlBeamPlate.services.beamEndConditions import EndCondition, withCondition
from activeControlBeamPlate.services.shapedSensorService import (
    ShapedSensorError,
    computeShapedSensor,
    sensorBeam,
)

geometry, materials = BeamGeometry(), BeamMaterials()


def figureSensor(**geometryChanges: float):
    """Figures 3.3 to 3.6: the homogeneous beam, simply supported, P = 6 and Q = 18."""
    beam, supports = sensorBeam(SensorBeam.homogeneous, replace(geometry, **geometryChanges),
                                materials, BeamSupports())
    return computeShapedSensor(beam, materials, supports, 6, 18)


@pytest.mark.parametrize(("mode", "strainPeak", "filteredLow", "filteredHigh"), [
    (1, 6.4, -0.040, 0.0),   # Figure 3.3
    (3, 58.0, -0.22, 0.37),  # Figure 3.4
    (5, 160.0, -1.0, 0.87),  # Figure 3.5
    (7, 315.0, -1.85, 2.0),  # Figure 3.6
])
def testTheOddModesAreThoseOfFigures33To36(mode, strainPeak, filteredLow, filteredHigh) -> None:
    sensor = figureSensor()

    strain, filtered = sensor.strainOf(mode), sensor.filteredStrainOf(mode)

    assert np.abs(strain).max() == pytest.approx(strainPeak, rel=0.03)
    assert filtered.min() == pytest.approx(filteredLow, rel=0.05, abs=1e-3)
    assert filtered.max() == pytest.approx(filteredHigh, rel=0.05, abs=1e-3)


def testTheSimplySupportedSensorIsAParabolaAsWideAsTheBeam() -> None:
    """Figure 3.2's first shape: zero at the ends, the beam's half-width in the middle."""
    sensor = figureSensor()
    x = sensor.position / 1000
    half = 0.295 / 2
    parabola = geometry.width / 2000 * (1 - (x / half) ** 2)

    assert sensor.shape.max() == pytest.approx(geometry.width / 2000)
    assert sensor.shape == pytest.approx(parabola, abs=2e-5)


def testTheShapeFollowsTheBeamsWidth() -> None:
    assert figureSensor(width=20.0).shape.max() == pytest.approx(0.010)


def testTheBendingModesGoAsNSquared() -> None:
    """A simply supported beam: f_n = n² f_1, within 0.5 % for the modes offered."""
    sensor = figureSensor()
    modes = np.arange(1, sensor.reliableModes + 1)

    ratios = sensor.frequencies[: modes.size] / (sensor.frequencies[0] * modes**2)

    assert ratios == pytest.approx(1.0, abs=0.005)


def testOnlyTheOddModesTheTermsDescribeWellAreOffered() -> None:
    assert figureSensor().oddModes() == [1, 3, 5, 7, 9]


def testAFreeFreeBeamHasNoVolumeDisplacementSensor() -> None:
    """Table 2.2's beam as it starts: free at both ends, so rigid motions no strain feels."""
    with pytest.raises(ShapedSensorError, match="rigid body"):
        computeShapedSensor(geometry, materials, BeamSupports(), 6, 18)


def testTheConfiguredBeamKeepsItsActuatorSensorAndSupports() -> None:
    """Clamped both ends, Table 2.2's piezoceramic on: not the simply supported parabola."""
    supports = BeamSupports()
    for end in ("left", "right"):
        supports = withCondition(supports, end, EndCondition.clamped, geometry, materials)
    beam, held = sensorBeam(SensorBeam.configured, geometry, materials, supports)

    sensor = computeShapedSensor(beam, materials, held, 6, 18)

    assert beam == geometry and held == supports
    # Figure 3.2's Encastrée - Encastrée: widest at the ends, the film turned over between.
    ends = max(abs(sensor.shape[0]), abs(sensor.shape[-1]))
    assert ends == pytest.approx(geometry.width / 2000)
    assert sensor.shape.min() < 0 < sensor.shape.max()


def testTheChoiceIsKept() -> None:
    shapedSensorService.saveChoice(ShapedSensorChoice(SensorBeam.configured, 5))

    assert shapedSensorService.loadChoice() == ShapedSensorChoice(SensorBeam.configured, 5)


def testItStartsOnTheFiguresBeamAndTheFirstMode() -> None:
    assert shapedSensorService.loadChoice() == ShapedSensorChoice(SensorBeam.homogeneous, 1)
