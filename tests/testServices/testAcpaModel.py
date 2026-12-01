"""Tests for the A.C.P.A. beam model: eq. 2.29 solved with polynomials, against the thesis."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from activeControlBeamPlate.models.beamActuation import BeamActuation, Excitation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.services.acpaModel import AcpaModel, openCircuitModulus
from activeControlBeamPlate.services.beamEndConditions import EndCondition, withCondition

geometry, materials = BeamGeometry(), BeamMaterials()  # Table 2.2


def model(supports: BeamSupports | None = None, actuation: BeamActuation | None = None,
          **terms: int) -> AcpaModel:
    return AcpaModel(geometry, materials, supports or BeamSupports(),
                     actuation or BeamActuation(), **terms)


def rollers() -> BeamSupports:
    """Held transversely, free axially and in rotation: the thesis's simply supported beam."""
    supports = BeamSupports()
    for end in ("left", "right"):
        supports = withCondition(supports, end, EndCondition.roller, geometry, materials)
    return supports


def testTheFreeFreeBeamHasTheNaturalFrequenciesOfTable23() -> None:
    """A.C.P.A.'s own values for the beam of Table 2.2, P = 6 and Q = 18."""
    thesis = np.array([189.67, 525.46, 1033.47, 1711.86, 2560.11])

    found = model().naturalFrequencies()[:5]

    assert found == pytest.approx(thesis, rel=1e-3)


def testTheSimplySupportedBeamHasTheNaturalFrequenciesOfTable21() -> None:
    """Rollers at both ends, as the comparison with [GIBBS et al. 1992] supported it."""
    thesis = np.array([84.83, 339.18, 762.60, 1354.39, 2113.59, 3038.76])

    found = model(rollers()).naturalFrequencies()[:6]

    assert found == pytest.approx(thesis, rel=3e-3)


def testTheMeanSquareVelocityIsEquation231() -> None:
    """The quadrature of eq. 2.30 against the thesis's closed form, eq. 2.31."""
    beam = model()
    frequency = 400.0
    coefficients = beam.coefficients(np.array([frequency]))[0, beam.axialTerms:]
    omega = 2 * np.pi * frequency
    closedForm = omega**2 / 4 * sum(
        coefficients[p] * np.conj(coefficients[q]) / (p + q + 1) * (1 - (-1) ** (p + q + 1))
        for p in range(beam.transverseTerms) for q in range(beam.transverseTerms)
    ).real

    assert beam.meanSquareVelocity(np.array([frequency]))[0] == pytest.approx(closedForm)


def testOffResonanceTheLevelsAreThoseOfFigure28() -> None:
    """Read off Figure 2.8's A.C.P.A. curve; the peaks depend on damping, these do not."""
    velocity = model().meanSquareVelocity(np.array([250.0, 2000.0, 3000.0]))

    assert 2e-11 < velocity[0] < 6e-11
    assert 2e-9 < velocity[1] < 5e-9
    assert 4e-9 < velocity[2] < 1e-8


def testTheResponseGoesAsTheVoltageSquaredAndIgnoresItsPhase() -> None:
    frequencies = np.array([300.0, 1500.0])
    base = model().meanSquareVelocity(frequencies)
    stronger = model(actuation=replace(BeamActuation(), voltageAmplitude=60.0,
                                       voltagePhase=75.0)).meanSquareVelocity(frequencies)

    assert stronger == pytest.approx(3600 * base)


def testPureBendingPushesNothingAxiallyAndPureExtensionNothingTransversely() -> None:
    """The second, identical actuator on the lower surface, at 180° or in phase."""
    bending = model(actuation=replace(BeamActuation(), excitation=Excitation.pureBending))
    extension = model(actuation=replace(BeamActuation(), excitation=Excitation.pureExtension))
    single = model()
    P = single.axialTerms

    assert np.abs(bending.force[:P]).max() < 1e-12
    assert bending.force[P:] == pytest.approx(2 * single.force[P:])
    assert np.abs(extension.force[P:]).max() < 1e-12
    assert extension.force[:P] == pytest.approx(2 * single.force[:P])


def testTheMatricesAreSymmetric() -> None:
    beam = model(rollers())

    assert np.allclose(beam.mass, beam.mass.T)
    assert np.allclose(beam.stiffness, beam.stiffness.T)


def testTheSensorTakesItsOpenCircuitModulus() -> None:
    """Eq. 2.23 with g = d / ξ: for Table 2.2's PVDF, about 1 % stiffer."""
    sensor = openCircuitModulus(2e9 + 0j, 23e-12, 106e-12)

    assert sensor.real == pytest.approx(2e9 / (1 - 23e-12**2 / 106e-12 * 2e9))
    assert 1.009 < sensor.real / 2e9 < 1.011


def testMoreTermsChangeLittle() -> None:
    """Section 2.2.6: the thesis's 6 and 18 are converged for this band."""
    thesisTerms = model().naturalFrequencies()[:5]
    more = model(axialTerms=8, transverseTerms=24).naturalFrequencies()[:5]

    assert more == pytest.approx(thesisTerms, rel=1e-3)


def testTooFewTermsAreRefused() -> None:
    with pytest.raises(ValueError, match="At least"):
        model(transverseTerms=1)
