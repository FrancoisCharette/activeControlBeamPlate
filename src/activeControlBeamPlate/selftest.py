"""Check that a build has everything it needs, and say so.

Worth having because what packaging loses, it loses quietly. A missing icon
gives a blank tile, a missing schematic an empty Schematic tab, a missing
manual a Help item that opens nothing offline, and a missing piece of numpy or
Qt Charts shows up only when a graph is worked out. None of them crashes at
start. A build can look fine from the outside and be broken in exactly the
ways nobody checks by hand.

So the build runs this and refuses to publish a bundle that fails it:

    ActiveControlBeamPlate.exe --selftest report.txt

Everything here is read-only. The window is built against a throwaway
settings file, so it never reads or writes the user's settings. It makes no
network request.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from activeControlBeamPlate import appConfig

expectedStructures = ["Beam", "Plate"]
# The thesis's reductions in pseudo-power, in dB, and how near the app must come.
beamReduction = 20.7 - -11.8  # Figure 4.17, the beam of Table 3.4 at 100 Hz
plateReduction = 24.4  # Figure 7.16, the plate of Table 5.3 at 125 Hz
tolerance = 2.0


def resourceChecks() -> list[tuple[str, bool, str]]:
    """Every bundled file the app reaches for, and whether it is there."""
    files = [
        ("applicationIcon", appConfig.iconFile),
        ("beamSchematic", appConfig.beamSchematicImage),
        ("plateSchematic", appConfig.plateSchematicImage),
        ("plateSensorSchematic", appConfig.plateSensorSchematicImage),
        ("plateSetupFrontDiagram", appConfig.plateSetupFrontDiagramImage),
        ("plateSetupFrontPhoto", appConfig.plateSetupFrontPhotoImage),
        ("plateSetupBackDiagram", appConfig.plateSetupBackDiagramImage),
        ("plateSetupBackPhoto", appConfig.plateSetupBackPhotoImage),
        ("manual", appConfig.manualPath),
    ]
    return [(name, path.is_file(), str(path)) for name, path in files]


def engineCheck() -> tuple[bool, str]:
    """Work out one beam and one plate example: numpy and both models came along."""
    try:
        from activeControlBeamPlate.models.activeControl import ControlBeam
        from activeControlBeamPlate.models.beamActuation import BeamActuation
        from activeControlBeamPlate.models.beamGeometry import BeamGeometry
        from activeControlBeamPlate.models.beamMaterials import BeamMaterials
        from activeControlBeamPlate.models.beamSupports import BeamSupports
        from activeControlBeamPlate.models.plateActiveControl import ControlPlate
        from activeControlBeamPlate.services.beamResponseService import BeamInputs
        from activeControlBeamPlate.services.plateActiveControlService import ControlInputs
        from activeControlBeamPlate.services.plateStructureViewService import (
            computeStructureView,
        )
        from activeControlBeamPlate.services.sideViewService import computeSideView

        beamInputs = BeamInputs(BeamGeometry(), BeamMaterials(), BeamSupports(), BeamActuation())
        beam = computeSideView(ControlBeam.table34, 100.0, beamInputs).pseudoPower.difference
        plateInputs = ControlInputs(ControlPlate.table53, None)
        plate = computeStructureView(125.0, plateInputs).pseudoPower.difference
    except Exception as exc:  # a build that cannot compute must say why
        return False, f"{type(exc).__name__}: {exc}"
    detail = f"beam at 100 Hz -{beam:.1f} dB, plate at 125 Hz -{plate:.1f} dB"
    if abs(beam - beamReduction) > tolerance or abs(plate - plateReduction) > tolerance:
        return False, f"unexpected results: {detail}"
    return True, detail


def windowCheck() -> tuple[bool, str]:
    """Build the window offscreen: proof that Qt, Qt Charts and every import came up.

    The heaviest thing a packaged build can drop is a Qt plugin, and that
    shows up here rather than as a window that never appears on a machine
    with no console to print the reason to.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    scratch = Path(tempfile.mkdtemp(prefix="activeControlBeamPlateSelftest"))
    appConfig.settingsFile = scratch / "settings.ini"
    try:
        from PySide6.QtWidgets import QApplication

        from activeControlBeamPlate.main import setAppIdentity
        from activeControlBeamPlate.ui.mainWindow import MainWindow

        application = QApplication.instance() or QApplication([])
        setAppIdentity(application)
        window = MainWindow()
        title = window.windowTitle()
        wornIcon = not window.windowIcon().isNull()
        structures = window.structureTabs.pageTitles()
        window.close()
        del application
    except Exception as exc:  # a build that cannot start must say why
        return False, f"{type(exc).__name__}: {exc}"
    if not title:
        return False, "the window has no title"
    if not wornIcon:
        return False, "the window is not wearing its icon"
    if structures != expectedStructures:
        return False, f"expected the tabs {expectedStructures}, found {structures}"
    return True, title


def report() -> tuple[str, bool]:
    """The whole report, and whether the build is shippable."""
    lines = [
        f"app={appConfig.appName} {appConfig.appVersion}",
        f"platform={sys.platform}",
        f"frozen={appConfig.isFrozen}",
        f"bundleRoot={appConfig.bundleRoot}",
        f"resourcesDir={appConfig.resourcesDir}",
    ]
    passed = True
    for name, found, detail in resourceChecks():
        lines.append(f"{name}={'ok' if found else 'MISSING'}  {detail}")
        passed = passed and found
    for name, check in (("window", windowCheck), ("engines", engineCheck)):
        ok, detail = check()
        lines.append(f"{name}={'ok' if ok else 'FAILED'}  {detail}")
        passed = passed and ok
    lines.append(f"result={'ok' if passed else 'FAILED'}")
    return "\n".join(lines), passed


def runSelfTest(reportPath: str | None = None) -> int:
    text, passed = report()
    if reportPath:
        Path(reportPath).write_text(text, encoding="utf-8")
    print(text)
    return 0 if passed else 1
