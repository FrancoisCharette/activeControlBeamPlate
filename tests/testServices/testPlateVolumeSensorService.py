"""Tests for the plate's volume displacement sensor: eq. 6.22 and Figure 6.4."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.models.plateVolumeSensor import (
    PlateVolumeSensor,
    PvdfFilm,
    SensorPlate,
)
from activeControlBeamPlate.services import (
    plateStripSensor,
    plateVolumeSensorService,
    settingsService,
)
from activeControlBeamPlate.services.paepModel import PaepModel
from activeControlBeamPlate.services.plateConfigurationService import tableConfiguration
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.services.plateStripSensor import StripGeometry

configured = PlateInputs(tableConfiguration(), PlateActuation())


def table53Geometry(sensor: PlateVolumeSensor = PlateVolumeSensor()) -> StripGeometry:
    model = PaepModel(plateVolumeSensorService.table53Configuration(), 12, 12)
    return StripGeometry(model, sensor, PvdfFilm())


def compute(sensor: PlateVolumeSensor = PlateVolumeSensor()):
    return plateVolumeSensorService.computeSensor(
        plateVolumeSensorService.SensorInputs(sensor, configured))


def testTheDefaultsAreFigure64s() -> None:
    sensor = PlateVolumeSensor()

    assert sensor.plate is SensorPlate.table53
    assert (sensor.xCentre, sensor.yCentre, sensor.halfWidth) == (240.0, 180.0, 10.0)
    assert (sensor.xShapeTerms, sensor.yShapeTerms, sensor.modeCount) == (4, 3, 7)
    assert PvdfFilm().ezy == PvdfFilm().ezx == 0.05


def testTable53sPlateHasTable54sNaturalFrequencies() -> None:
    """The first seven modes, against the P.A.E.P. column of Table 5.4."""
    frequencies, _ = plateStripSensor.realModes(table53Geometry().model, 7)

    thesis = [140.4, 246.1, 322.8, 418.6, 419.8, 584.4, 602.0]
    assert frequencies == pytest.approx(thesis, rel=0.005)


def testTheDesignMakesEachModesChargeItsVolume() -> None:
    """Eq. 6.22, row by row: under eq. 6.14's narrow strips, the signal is the volume."""
    geometry = table53Geometry()
    strips = plateStripSensor.design(geometry)
    _, modes = plateStripSensor.realModes(geometry.model, 7)
    halfWidth = geometry.sensor.halfWidth * 1e-3
    columns = np.hstack([geometry.powerColumns(True, 4), geometry.powerColumns(False, 3)])
    narrow = columns @ np.concatenate([strips.xShape, strips.yShape]) * halfWidth

    signal = modes.T @ narrow * strips.signalPerCharge

    assert signal == pytest.approx(modes.T @ geometry.model.volume, rel=1e-9, abs=0)


def testTheRealStripsComeCloseAndCloserAsTheyNarrow() -> None:
    """Eqs. 6.13 and 6.18 without the approximation: off by what the width adds."""
    errors = []
    for halfWidth in (10.0, 2.0):
        geometry = table53Geometry(PlateVolumeSensor(halfWidth=halfWidth))
        strips = plateStripSensor.design(geometry)
        _, modes = plateStripSensor.realModes(geometry.model, 7)
        exact = modes.T @ plateStripSensor.signalWeights(geometry, strips)
        volumes = modes.T @ geometry.model.volume
        errors.append(np.abs(exact - volumes).max() / np.abs(volumes).max())

    assert errors[0] < 0.01
    assert errors[1] < errors[0] / 10


def testTheShapesReachOneAtTheirWidest() -> None:
    response = compute()

    widest = max(np.abs(response.xShape).max(), np.abs(response.yShape).max())
    assert widest == pytest.approx(1.0, abs=1e-3)
    assert response.xPositions[[0, -1]] == pytest.approx([0.0, 500.0])
    assert response.yPositions[[0, -1]] == pytest.approx([0.0, 398.0])


def testFigure64IsOverTheBandWithTheSecondaryActuator() -> None:
    response = compute()

    assert response.frequencies[[0, -1]] == pytest.approx([100.0, 500.0])
    assert response.frequencies.size == 801
    assert response.modeFrequencies.size == 7
    assert response.isFinite()
    # At the (1,1) resonance the sensor reads the volume; between modes it need not.
    peak = int(np.argmax(response.volume))
    assert response.frequencies[peak] == pytest.approx(140.5, abs=1.0)
    assert response.signal[peak] == pytest.approx(response.volume[peak], rel=0.02)


def testTheShapesAreThisAppsReadingOfFigure64() -> None:
    """Values of P.A.E.P. modes and e_zy = e_zx; the thesis's come from measured modes."""
    response = compute()

    assert response.xShape[[0, 100, 200]] == pytest.approx([-0.803, 0.07, -0.976], abs=0.02)
    assert response.yShape[[0, 100, 200]] == pytest.approx([-1.0, -0.05, -0.705], abs=0.02)


def testRAndSSetTheNumberOfModes() -> None:
    response = compute(PlateVolumeSensor(xShapeTerms=3, yShapeTerms=2))

    assert response.modeFrequencies.size == 5


def testTheConfiguredPlateIsDrivenAsActuationSays() -> None:
    actuation = PlateActuation(actuator=DrivenActuator.primary, frequencyStart=50.0,
                               frequencyEnd=150.0, frequencyStep=1.0, xTerms=10, yTerms=10)
    inputs = plateVolumeSensorService.SensorInputs(
        PlateVolumeSensor(plate=SensorPlate.configured), PlateInputs(tableConfiguration(),
                                                                     actuation))

    response = plateVolumeSensorService.computeSensor(inputs)

    assert inputs.study().actuation is actuation
    assert response.frequencies[[0, -1]] == pytest.approx([50.0, 150.0])
    assert response.xPositions[-1] == pytest.approx(480.0)  # Table 5.1's length


def testAnIllConditionedDesignIsNotSolved(monkeypatch) -> None:
    monkeypatch.setattr(plateStripSensor, "worstCondition", 1.0)

    with pytest.raises(np.linalg.LinAlgError):
        compute()


def testEachProblemIsSaid() -> None:
    plate = plateVolumeSensorService.table53Configuration().plate
    sensor = PlateVolumeSensor(xCentre=495.0, yCentre=5.0, xShapeTerms=0, yShapeTerms=7)

    problems = plateVolumeSensorService.problemsWith(sensor, plate)

    assert len(problems) == 4
    assert any("R, along x" in problem for problem in problems)
    assert any("S, along y" in problem for problem in problems)
    assert any("strip along x" in problem and "398" in problem for problem in problems)
    assert any("strip along y" in problem and "500" in problem for problem in problems)
    assert plateVolumeSensorService.problemsWith(PlateVolumeSensor(), plate) == []
    assert "half-width" in plateVolumeSensorService.problemsWith(
        PlateVolumeSensor(halfWidth=0.0), plate)[0]


def testTheStripsAreCheckedAgainstThePlateChosen() -> None:
    sensor = PlateVolumeSensor(plate=SensorPlate.configured, xCentre=485.0)
    configuration = tableConfiguration()  # 480 mm long

    plate = plateVolumeSensorService.plateOf(sensor, configuration)

    assert plate.length == 480.0
    assert plateVolumeSensorService.problemsWith(sensor, plate)
    assert not plateVolumeSensorService.problemsWith(
        replace(sensor, plate=SensorPlate.table53),
        plateVolumeSensorService.plateOf(replace(sensor, plate=SensorPlate.table53),
                                         configuration))


def testItIsKept() -> None:
    sensor = PlateVolumeSensor(plate=SensorPlate.configured, xCentre=259.0, yCentre=176.0,
                               xShapeTerms=3, yShapeTerms=4, halfWidth=5.0)

    plateVolumeSensorService.saveSensor(sensor)

    loaded = plateVolumeSensorService.loadSensor()
    assert loaded == sensor
    assert isinstance(loaded.xShapeTerms, int)


def testNothingOrSomethingUnreadableSavedMeansTheDefaults() -> None:
    assert plateVolumeSensorService.loadSensor() == PlateVolumeSensor()
    settingsService.writeValues({"plateVolumeSensor/plate": "round",
                                 "plateVolumeSensor/xCentre": "near the middle"})

    assert plateVolumeSensorService.loadSensor() == PlateVolumeSensor()
