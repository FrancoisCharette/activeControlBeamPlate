"""Tests for the check that decides whether a build is shippable.

This one gates a release, so it has to fail when something is genuinely
missing. A self-test that passes unconditionally is worse than none: it turns
a broken build into a signed-off one.
"""

from __future__ import annotations

import pytest

from activeControlBeamPlate import appConfig, selftest


def failures() -> list[str]:
    return [name for name, found, _ in selftest.resourceChecks() if not found]


def testEveryBundledThingIsChecked() -> None:
    names = [name for name, _, _ in selftest.resourceChecks()]

    assert names == ["applicationIcon", "beamSchematic", "plateSchematic",
                     "plateSensorSchematic", "plateSetupFrontDiagram", "plateSetupFrontPhoto",
                     "plateSetupBackDiagram", "plateSetupBackPhoto", "manual"]


def testACheckoutPassesItsOwnCheck() -> None:
    assert failures() == []


@pytest.mark.parametrize(("setting", "name"), [
    ("iconFile", "applicationIcon"),
    ("beamSchematicImage", "beamSchematic"),
    ("plateSchematicImage", "plateSchematic"),
    ("plateSensorSchematicImage", "plateSensorSchematic"),
    ("plateSetupBackPhotoImage", "plateSetupBackPhoto"),
    ("manualPath", "manual"),
])
def testAMissingFileIsCaught(monkeypatch, tmp_path, setting: str, name: str) -> None:
    """The failure this exists for: packaging dropped a file."""
    monkeypatch.setattr(appConfig, setting, tmp_path / "gone")

    assert failures() == [name]


def testTheWindowIsBuiltWithItsTabsAndIcon(qapp, monkeypatch) -> None:
    monkeypatch.setattr(appConfig, "settingsFile", appConfig.settingsFile)  # restored after
    ok, detail = selftest.windowCheck()

    assert ok, detail
    assert detail == appConfig.windowTitle


def testTheWindowCheckNeverTouchesTheRealSettings(qapp, monkeypatch, tmp_path) -> None:
    """It points the app at a scratch folder before building anything."""
    realSettings = tmp_path / "real" / "settings.ini"
    monkeypatch.setattr(appConfig, "settingsFile", realSettings)

    ok, _detail = selftest.windowCheck()

    assert ok
    assert not realSettings.exists()
    assert appConfig.settingsFile != realSettings


def testTheEnginesGiveTheThesissReductions() -> None:
    ok, detail = selftest.engineCheck()

    assert ok, detail
    assert "beam at 100 Hz -30.7 dB" in detail
    assert "plate at 125 Hz -23.5 dB" in detail


def testAWrongResultFailsTheEngineCheck(monkeypatch) -> None:
    """Numbers that come out but are wrong - a mismatched numpy, say - must not pass."""
    monkeypatch.setattr(selftest, "plateReduction", 40.0)

    ok, detail = selftest.engineCheck()

    assert not ok
    assert detail.startswith("unexpected results")


def testTheReportNamesTheVersionAndPasses(qapp, monkeypatch) -> None:
    monkeypatch.setattr(appConfig, "settingsFile", appConfig.settingsFile)
    text, passed = selftest.report()

    assert passed, text
    assert f"app={appConfig.appName} {appConfig.appVersion}" in text
    assert "result=ok" in text
    assert "MISSING" not in text


def testAFailedCheckShowsUpInTheReportAndTheExitCode(qapp, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(appConfig, "settingsFile", appConfig.settingsFile)
    monkeypatch.setattr(appConfig, "iconFile", tmp_path / "gone.ico")

    text, passed = selftest.report()

    assert not passed
    assert "applicationIcon=MISSING" in text
    assert "result=FAILED" in text
    assert selftest.runSelfTest(str(tmp_path / "report.txt")) == 1


def testTheReportIsWrittenWhereItIsAsked(qapp, monkeypatch, tmp_path) -> None:
    """A windowed build has no console, so the file is the whole output."""
    monkeypatch.setattr(appConfig, "settingsFile", appConfig.settingsFile)
    target = tmp_path / "selftest.txt"

    code = selftest.runSelfTest(str(target))

    assert code == 0
    assert "result=ok" in target.read_text(encoding="utf-8")


def testFromSourceTheBundleIsTheCheckout() -> None:
    assert not appConfig.isFrozen
    assert appConfig.bundleRoot == appConfig.projectRoot
    assert appConfig.manualPath == appConfig.projectRoot / "docs" / "manual" / "README.md"
    package = appConfig.projectRoot / "src" / "activeControlBeamPlate"
    assert appConfig.resourcesDir == package / "resources"


def testTheExecutableNameIsSafeInAPath() -> None:
    """No space to quote, and no "&", which cmd reads as "and then"."""
    assert appConfig.executableName.isalnum()
