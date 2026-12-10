"""Application configuration — paths, defaults, and metadata."""

from __future__ import annotations

import os
import sys
from pathlib import Path

appName = "Active Control Beam & Plate"
appVersion = "0.1.0"
organizationName = "Charette-AI-Group"

# Help > About contents
editorName = "Francois Charette, PhD"
aiAgentName = "Claude - Opus 5"
copyrightHolder = "Charette AI Group, LLC"
# The thesis app lives in the author's personal account, not the group's
# organization the template defaults to (a private repo).
repoUrl = "https://github.com/FrancoisCharette/activeControlBeamPlate"

# Donate button, shared across the Charette AI Group applications so they look
# like they come from the same place.
donateUrl = "https://www.paypal.com/donate/?hosted_button_id=FEM4WLD7LHY36"
donateColour = "#f0b232"
donateTextColour = "#1f1e1b"
donatePressedColour = "#d9991f"

projectRoot = Path(__file__).resolve().parents[2]

# In the standalone build (tools/buildExe.py) the package lives inside an
# archive rather than on disk, so bundled files come from the extraction
# directory instead. Getting this wrong is the classic "works from source, no
# icon in the .exe" bug.
isFrozen = bool(getattr(sys, "frozen", False))
# What everything bundled hangs off: the extraction directory when frozen,
# the checkout when not.
bundleRoot = Path(getattr(sys, "_MEIPASS", projectRoot)) if isFrozen else projectRoot
if isFrozen:
    resourcesDir = bundleRoot / "activeControlBeamPlate" / "resources"
else:
    resourcesDir = Path(__file__).resolve().parent / "resources"
# The standalone build's names. No spaces, and no "&" - which cmd reads as
# "and then" - in the executable or its folder; people see appName.
executableName = "ActiveControlBeamPlate"
# Figure 2.1 of the thesis, "Diagram of the system considered" (page 21): the
# beam with its actuator and sensor. Rendered at 600 dpi from the drawing in
# the original PDF, so it stays sharp at any window size. Its labels are the
# original French ones.
beamSchematicImage = resourcesDir / "beamSchematic.png"
# Figure 5.1, "Diagram of the plate-actuator configuration considered" (page
# 110): the plate with its edge springs and one actuator, in plan and in
# section A-A. Rendered the same way. It has no sensor; the thesis adds the
# PVDF strips to the plate in chapter 6 (Figure 6.3, below).
plateSchematicImage = resourcesDir / "plateSchematic.png"
# Figure 6.3, "Typical configuration of the PVDF strips" (page 135): the two
# shaped PVDF strips on the plate, one along x at y_ct and one along y at x_ct,
# with the symbols of eqs. 6.11 to 6.17. Rendered the same way.
plateSensorSchematicImage = resourcesDir / "plateSensorSchematic.png"
# Figure 6.6, "Diagrams and photos of the experimental setup of the clamped
# plate" (page 144), shown under Figure 5.1: the front and the back of the
# plate, each a diagram and a photo. The diagrams are rendered the same way as
# the figures above and follow the theme; the photos are the thesis's own
# 288-pixel scans, kept as they are. They are rendered from the page, one
# pixel per pixel of the scan, not extracted: the PDF stores both upside down
# and turns them the right way up only where it places them.
plateSetupFrontDiagramImage = resourcesDir / "plateSetupFrontDiagram.png"
plateSetupFrontPhotoImage = resourcesDir / "plateSetupFrontPhoto.png"
plateSetupBackDiagramImage = resourcesDir / "plateSetupBackDiagram.png"
plateSetupBackPhotoImage = resourcesDir / "plateSetupBackPhoto.png"
# Drawn by tools/makeIcons.py. The app runs without one if it is missing.
iconFile = resourcesDir / "activeControlBeamPlate.ico"
# Set this to 1 to start straight into the window, with no splash screen.
noSplashEnvVar = "ACTIVE_CONTROL_BEAM_PLATE_NO_SPLASH"
# Windows groups taskbar buttons by this ID. Without one, a window started by
# pythonw.exe is filed under Python and shows Python's icon, not this app's.
appUserModelId = f"{organizationName}.ActiveControlBeamPlate"

# Help > User Manual, the offline copy. Rooted at the bundle when frozen and at
# the checkout otherwise, for the same reason resourcesDir is: a built app has
# no source tree above it, and projectRoot would climb out of it.
manualPath = bundleRoot / "docs" / "manual" / "README.md"
# The published manual: the same file on GitHub, which renders its markdown
# and tables where a local .md opened in an editor does not. The repo is
# public, so this answers; the app checks that it does before opening it, and
# falls back to the local copy above with no network.
manualUrl = f"{repoUrl}/blob/main/docs/manual/README.md"
# How long to wait for the published copy before falling back to the local one.
manualTimeoutSeconds = 3.0

appDataDir = Path(os.environ.get("APPDATA", str(Path.home()))) / appName
settingsFile = appDataDir / "settings.ini"
windowTitle = appName
defaultWindowWidth = 800
defaultWindowHeight = 600
