# Active Control Beam & Plate

Companion app for a Ph.D. thesis on the active control of beams and plates. PySide6.

The thesis covers many configurations, so the app is built to grow one step at a time: the
window is a tree of tabs, and each step adds a tab somewhere in that tree.

## What it does today

- A **Beam** tab and a **Plate** tab — the most basic parameter, so it is chosen first.
- Under each, a second row of tabs: **Configuration**, **Actuation**, **Sensing** and
  **Active Control**. Beam's Active Control has two tabs of its own: **Acoustic Radiation** and
  **Side View**; Plate's has **Acoustic Radiation** and **Structure Views**.
- Under each Configuration, a third row: **Parameters**, then **Schematic** for reference.
- **Beam > Configuration > Schematic** shows Figure 2.1 of the thesis, the beam with its
  actuator and sensor, rendered at 600 dpi from the drawing in the original PDF. It is drawn
  in the theme's text colour on the page's own colour, and follows Help > Theme.
- **Beam > Configuration > Parameters** has an input for everything Figure 2.1 defines:
  - the dimensions, in mm: lengths L<sub>x</sub><sup>pt</sup>, L<sub>x</sub><sup>a</sup>,
    L<sub>x</sub><sup>c</sup>; positions x<sub>a</sub>, x<sub>c</sub>; the shared width
    L<sub>y</sub>; thicknesses L<sub>z</sub><sup>pt</sup>, L<sub>z</sub><sup>a</sup>,
    L<sub>z</sub><sup>c</sup>. They start at Table 2.2;
  - Table 2.2's material rows, in a Materials grid with a column per part: density, complex
    Young's modulus, the sensor's permittivity ξ, and d<sub>zx</sub>, e<sub>zx</sub> for the
    actuator and sensor;
  - the six end springs K<sub>V</sub>, K<sub>H</sub>, K<sub>T</sub> at each end (equation 2.25),
    as complex stiffnesses: real part + j × imaginary part (the damping), typed in scientific
    notation if wished (`1e12`). They start at 0, a free-free beam, as in chapter 2's
    experiments. Each end has a **Condition** button (Free, Pinned, Roller, Clamped) that fills
    the real parts with this app's recommended stiffnesses - 10<sup>6</sup> times the beam's
    own EI/L³, EA/L or EI/L for each held motion, within 0.05 % of an ideal support on the
    first three modes - and a **Damping** button (0 to 10 %) that sets the imaginary parts to
    a loss factor times the real parts.

  Everything is kept as it is typed, and a line under the inputs says when the values do not
  describe a beam that can be built.
- **Plate > Configuration > Schematic** shows Figure 5.1 at the top, the plate with its edge
  springs and one actuator, in plan and in section A-A, rendered and themed the same way. The
  figure has no sensor; Plate > Sensing > Schematic shows the plate's PVDF strips. Under it,
  Figure 6.6, the clamped plate of the experiments: its front (the PVDF strip along x) and its
  back (the strip along y), each a diagram and a photo. The thesis stacks the two halves; here
  they sit side by side, four pictures in one row, so the figure fits under Figure 5.1. The
  diagrams follow the theme; the photos are shown as they are. The two figures share the
  height evenly.
- **Plate > Configuration > Parameters** is Table 5.1 laid out as printed - the primary
  actuator, the secondary actuator and the plate side by side: dimensions, density, complex
  Young's modulus, Poisson's ratio, and for the actuators e<sub>zx</sub>, d<sub>zx</sub> and
  the centre position (x<sub>a</sub>, y<sub>a</sub>) from the plate's centre. Under it, the
  transverse and rotational edge springs of Figure 5.1 for each of the four edges, per metre of
  edge, complex. Table 5.1's plate is simply supported but the thesis gives no spring values,
  so they start at the app's Simply Supported springs. Each edge, and All Edges at once, has a **Condition** button (Free,
  Simply Supported, Clamped) - a held spring is 10<sup>6</sup> times the plate's own D/L³ or
  D/L across that edge, within 0.1 % of ideal edges on the first six modes - and a
  **Damping** button, as on the beam. Kept as typed, checked (an actuator past an edge, two overlapping), and
  restorable to Table 5.1.
- **Plate > Actuation** recreates Figures 5.2 and 5.3: the plate's mean square velocity
  (eq. 5.11) and volume displacement (eq. 5.13) over a band, with the primary or the secondary
  actuator driven, by the static model of Kim et al. (a simply supported plate, weightless
  actuators, eqs. 5.15-5.17 - drawn only while all four edges are Simply Supported, the one
  plate it holds for) and by the P.A.E.P. model (Rayleigh-Ritz with the edge springs and
  both actuators' mass and stiffness, eq. 5.10 and appendix B). Two side by side, or one above
  the other in a narrow window.
- **Beam > Actuation** is how the actuator is driven (chapter 2): the **Excitation** -
  Asymmetric, the one actuator of Figure 2.1, or Symmetric with a second identical actuator
  facing it on the lower surface, for Pure Bending (180°) or Pure Extension (0°); the **Applied
  Voltage**, amplitude and phase, 1 V at 0° by default as in the thesis's simulations; and the
  **Frequency Band** the response is worked out over, 1 to 3200 Hz in 1 Hz steps by default,
  the band of chapter 2's figures. It flags a symmetric excitation whose lower actuator would
  sit on the sensor - which Table 2.2's, covering the whole lower surface, always does.
- At the bottom of **Beam > Actuation**, the beam's **transverse mean square velocity** over
  the band, on a log scale as Figure 2.8 draws it. It is the A.C.P.A. model of chapter 2:
  eq. 2.29 assembled from the energies of section 2.2.5 and solved at every frequency with
  the polynomials (2x/L)<sup>p</sup> of eqs. 2.26-2.27 (P = 6, Q = 18 by default, as the
  thesis), off the interface thread, each time anything on Configuration > Parameters or
  Actuation changes. It reproduces Table 2.3's free-free natural frequencies within 0.1 %,
  Table 2.1's simply supported ones within 0.3 %, and Figure 2.8's levels off resonance.
  Moving the mouse along it shows a cursor with the frequency and value at that point.
- **Beam > Sensing** has three tabs. **Shaped PVDF Sensor** recreates Figures 3.3 to 3.6: an
  odd mode's strain, times the shape of a PVDF film cut to measure volume displacement (eqs.
  3.16-3.18), equals the strain the film integrates - with a popup for the odd mode and one
  for the beam (homogeneous and simply supported as the figures, or as configured). **Surface
  Strains** shows the sensor's voltage over the same band as Actuation (eq. 2.35) and its two
  parts - the integrals of the surface strain from the axial and from the transverse
  displacement - as Figure 2.12 draws them: solid, dotted and dashed, in a legend, with a
  cursor reading all three. Its anti-resonances fall where Figures 2.12 and 2.13 have them;
  its levels are about 1.37 times under the thesis's, a constant sensor scale the manual
  discusses. **PVDF Sensor Output** recreates Figure 3.9:
  two such films on Table 3.2's two-actuator beam (or Table 3.4's clamped-free one, or the
  configured one), one shaped for the beam with its actuators and one for the beam alone,
  their voltages over the band - worked out by eq. 3.14 as the thesis did, or by eq. 3.10, the
  film's own integral, where the bare beam's shape turns out the better volume displacement
  sensor. Below it, as Figure 3.12, the beam's volume displacement (eq. 3.9) and the one each
  film reports.
- **Beam > Active Control > Acoustic Radiation** recreates Figures 4.2 to 4.6 (Table 3.2's simply supported beam)
  or 4.7 to 4.11 (Table 3.4's clamped-free one): the first five modes' radiation efficiencies
  over k₀Lₓ (eq. 4.14), and, before and after a secondary actuator cancels the volume
  displacement (eq. 4.19), the sound power the baffled beam radiates (eq. 4.6), its radiation
  efficiency, its mean square velocity (eq. 2.30) and its volume displacement (eq. 3.9), with
  each actuator's alone. Two by two when the window is wide enough, one above another when
  not. Worked out the first time the tab is shown.
- **Beam > Active Control > Side View** recreates Figures 4.17 to 4.22: the beam at one
  frequency, before and after control - a table of its mean square velocity, volume
  displacement and normalized pseudo-power (eq. 4.21), the sound pressure over a quarter circle
  1.2 m above it, drawn as the thesis draws it between its two baffles, and its transverse
  deflection. Any frequency from 1 Hz to 5 kHz on either controlled beam, or one of the thesis's
  six examples from a popup.
- **Plate > Sensing** has two tabs. **Schematic** shows Figure 6.3, the plate's two PVDF
  strips shaped to measure its volume displacement, rendered and themed like the other figures,
  with a key under it to the symbols of their equations (y<sub>ct</sub>, x<sub>ct</sub>,
  2μ<sub>x</sub>, 2μ<sub>y</sub>, F̂(x), F̂(y); eqs. 6.11-6.17). **Volume Displacement**
  recreates Figure 6.4: the strips shaped by eq. 6.22 for the first R + S modes of Table 5.3's
  clamped plate (or the configured one), each drawn as its outline ±F̂, and below, the strips'
  signal worked out across their real width (eqs. 6.13 + 6.18) beside the plate's volume
  displacement, 100 to 500 Hz, secondary actuator. x<sub>ct</sub>, y<sub>ct</sub>, μ, R and S
  (4 and 3 by default) are inputs. The thesis used measured modes and a measured volume
  displacement; here both are the P.A.E.P. model's, whose first seven natural frequencies
  match Table 5.4's within 0.5 %, and the film's e<sub>zy</sub> is taken equal to its
  e<sub>zx</sub>. With these modes Figure 6.4's strips follow the volume displacement within
  a factor of two up to about 420 Hz, and closely at its resonances, where the thesis's
  measured ones do not.
- **Plate > Active Control > Acoustic Radiation** recreates Figures 7.1 and 7.2 for Table 5.3's
  clamped plate (or the configured one): the first five modes' radiation efficiencies over
  k₀L<sub>x</sub>, each named (m,n) by its half-waves, and the power the plate radiates from
  10 to 500 Hz with 1 V on the primary actuator, before control and with the secondary at the
  voltage that cancels the volume displacement (section 7.3). The modes of Figure 7.1 are the
  bare plate's, without its actuators, which would otherwise mix the near-equal (3,1) and
  (2,2). The power is the far field integrated over the half-space (`plateRadiation`) rather
  than Berry's 12-term series (eq. 7.1); both figures come out as the thesis's: about 20 dB less
  power below 200 Hz off resonance, 55 dB at the (1,1) mode, and a rise near 465 Hz where the
  secondary lacks authority.
- **Plate > Active Control > Structure Views** recreates Figures 7.16 to 7.31 from the model: the
  plate at one frequency, before control and with the secondary cancelling the volume
  displacement - a table of mean square velocity, volume displacement and pseudo-power in the
  half plane x = 0 (eqs. 7.6-7.7), the pressure over a half circle in that plane at 1.2 m, and
  the transverse displacement as contour maps with the actuators outlined. **Thesis Example**
  jumps to any of section 7.5's frequencies - the model's 125, 140, 165, 246, 275, 322, 375 and
  419 Hz (Figures 7.16-7.23) and the measured 139, 320 and 425 Hz (Figures 7.25, 7.29, 7.31).
  The measured figures cannot be recreated, only the model at their frequencies. At 125 Hz the
  table comes within 1 dB of Figure 7.16's (24.4 dB less pseudo-power in the thesis, 23.5 here);
  the thesis gives neither its microphones' distance nor its pseudo-power's normalization, so its
  absolute levels differ.
- The app reopens as it was left: the window's position and size (maximised included), and the
  open tab at every level - each structure keeps its own sub-tab. See *Where settings live*.
- Every tab control, at any depth, is highlighted the way 26wagerBook's are: the tabs share the
  full width, and the open one is bold and painted like its page, under an accent bar.
- From the template: File / Help menus, light / dark theme under **Help > Theme**, the user
  manual on F1, the About box, and failures shown in a dialog rather than on the status bar.
  File > New / Open / Save are still the template's placeholders.

The user manual is in [`docs/manual/README.md`](docs/manual/README.md). **Help > User Manual**
(F1) opens it on GitHub, where it renders properly; `manualUrl` in `appConfig.py` says where. The
app first checks that the page answers, off the interface thread, and opens the copy in the
checkout instead when there is no network. The GitHub page shows what is pushed, so push a
manual change for the menu to show it.

## One-time setup

Already done when the app was created; repeat it only if `.venv` is deleted or the folder moves.
The quotes matter: PowerShell reads the `&` in the folder name as an operator without them.

```powershell
cd 'W:\projects\26activeControlBeam&Plate'
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Daily workflow

```powershell
cd 'W:\projects\26activeControlBeam&Plate'
.\.venv\Scripts\Activate.ps1
active-control-beam-plate
```

Or without the script entry point:

```powershell
python -m activeControlBeamPlate.main
```

Or just double-click **`runApp.cmd`** in the project folder.

## Tests and lint

```powershell
pytest
ruff check src tests tools
```

A plain `pytest` opens windows briefly and runs everything. Setting `QT_QPA_PLATFORM=offscreen`
runs without windows, and skips the few tests that need a real light / dark switch.

## Standalone build and releases

`.github/workflows/build.yml` builds the Windows app on every push, as Strand Slip's does: it runs
the tests (offscreen) and ruff, then `tools/buildExe.py` (PyInstaller,
`activeControlBeamPlate.spec`, one folder), which checks that the icon, the three schematics, the
manual and Qt Charts landed in the bundle, that Windows reads the version stamped into the .exe
(`tools/windowsVersionInfo.py`), and then runs the built `ActiveControlBeamPlate.exe --selftest`
(`selftest.py`). That builds the window offscreen against a scratch settings file and works out
the beam at 100 Hz and the plate at 125 Hz, which must come within 2 dB of the thesis's
reductions, since a windowed build has no console to say it failed. `tools/buildInstaller.py`
then compiles a per-user Inno Setup installer (`installer/activeControlBeamPlate.iss`), and the
bundle is also zipped as a portable copy. Both are kept as the run's artifacts.

The installer needs no administrator rights, installs to `ActiveControlBeamPlate` under the
user's programs folder (no `&` in the path) and keeps the settings when uninstalling.

To publish a release, raise `appVersion` in `appConfig.py` (and the copies in `pyproject.toml`
and `src/activeControlBeamPlate/__init__.py`, which a test keeps in step), commit, and push a tag:

```powershell
git tag -a v0.2.0 -m "What changed"
git push origin v0.2.0
```

The workflow refuses a tag that differs from `appConfig.appVersion`, and attaches
`activeControlBeamPlateSetup-<version>.exe` and `ActiveControlBeamPlate-<version>-portable.zip`
to a GitHub Release whose notes are the tag's message. To build locally (needs Inno Setup 6:
`winget install JRSoftware.InnoSetup`):

```powershell
pip install -e ".[build]"
python tools/buildExe.py
python tools/buildInstaller.py
```

Both land in `dist/`, which git ignores.

## Where settings live

`%APPDATA%\Active Control Beam & Plate\settings.ini`, written by `services/settingsService.py`:

| Key | Holds | Written |
|-----|-------|---------|
| `appearance/theme` | The Help > Theme choice | When it is chosen |
| `window/geometry` | The window's position and size, as Qt's geometry blob | When the window closes |
| `beam/geometry/...` | The Beam > Parameters dimensions, in mm, one key per field of `BeamGeometry` | When one is changed |
| `beam/actuation/<field>` | The Beam > Actuation values: `excitation` by name, the voltage and the band as numbers | When one is changed |
| `beam/materials/<field>` | The Table 2.2 materials, one key per number of `BeamMaterials` (`beamYoungsModulus/imag`) | When one is changed |
| `beam/supports/<spring>/real`, `.../imag` | The six end springs, real and imaginary parts, one pair per field of `BeamSupports` | When one is changed |
| `plate/<path>` | The Plate > Parameters values, one key per number of `PlateConfiguration` by its path (`plate/primaryActuator/positionX`, `plate/supports/edgeXNegative/transverse/real`) | When one is changed |
| `plateActuation/<field>` | The Plate > Actuation values: `actuator` by name, the voltage, the band and the terms as numbers | When one is changed |
| `plateActiveControl/plate` | The plate Plate > Active Control > Acoustic Radiation shows, by name | When it is changed |
| `plateStructureView/plate`, `.../frequency` | The plate and frequency Plate > Active Control > Structure Views shows | When either is changed |
| `plateVolumeSensor/<field>` | The Plate > Sensing > Volume Displacement values: `plate` by name, x<sub>ct</sub>, y<sub>ct</sub>, μ, R and S as numbers | When one is changed |
| `window/openTabs` | The open tab of every tab control, as JSON: `{"": "Plate", "Beam": "Actuation", ...}` | When the window closes |

A tab control's key is the titles of the tabs above it, joined with `/` (`""` for Beam / Plate,
`"Beam"` for the tabs under Beam). Titles rather than positions, so after a tab is renamed or
removed only that level falls back to its first tab. Delete the file to start as on a first run.
Tests never touch it: an autouse fixture points it at a temporary folder.

## How the app grows

The window holds one `TabbedView` — the Beam / Plate switch — and each of its pages is a
`TabbedView` too. A `TabbedView` is a highlighted tab control whose pages are views; a page can
be a `TabbedView` again, for as many levels as a configuration needs.

```text
MainWindow
└── StructureTabsView              Beam | Plate
    ├── BeamView                   Configuration | Actuation | Sensing | Active Control
    │   ├── BeamConfigurationView  Parameters | Schematic
    │   │   ├── BeamSchematicView  Figure 2.1
    │   │   └── BeamParametersView the dimensions of Figure 2.1
    │   ├── BeamActuationView      excitation, voltage, frequency band, mean square velocity
    │   ├── BeamSensingView        Shaped PVDF Sensor | Surface Strains | PVDF Sensor Output
    │   │   ├── BeamShapedPvdfSensorView   Figures 3.3 to 3.6, with an odd mode popup
    │   │   ├── BeamSurfaceStrainsView     Figure 2.12: the sensor's voltage and its two parts
    │   │   └── BeamPvdfSensorOutputView   Figures 3.9 and 3.12: two shaped films compared
    │   └── BeamActiveControlView  Acoustic Radiation | Side View
    │       ├── BeamAcousticRadiationView  Figures 4.2 to 4.6: radiation, before and after control
    │       └── BeamSideView               Figures 4.17 to 4.22: the beam at one frequency
    └── PlateView                  Configuration | Actuation | Sensing | Active Control
        ├── PlateConfigurationView Parameters | Schematic
        │   ├── PlateSchematicView  Figure 5.1, and Figure 6.6 under it (PlateSetupFigureView)
        │   └── PlateParametersView Table 5.1 and the edge springs
        ├── PlateActuationView     Figures 5.2 and 5.3: static model and P.A.E.P.
        ├── PlateSensingView       Schematic | Volume Displacement
        │   ├── PlateSensorSchematicView    Figure 6.3: the two PVDF strips and their symbols
        │   └── PlateVolumeDisplacementView Figure 6.4: the strips' shapes and their signal
        └── PlateActiveControlView Acoustic Radiation | Structure Views
            ├── PlateAcousticRadiationView  Figures 7.1 and 7.2: radiation, before and after control
            └── PlateStructureViewsView     Figures 7.16 to 7.31: the plate at one frequency
```

Every view under Beam and Plate is a `TabbedView` with its own file in `ui/beam/` or
`ui/plate/`, so Beam's and Plate's versions of a tab can grow apart. A view with nothing in it
shows a line saying so until it gets content.

### Adding a tab

1. **Write the page** in the folder of the structure it belongs to, `ui/beam/` or `ui/plate/`.
   A page with content inherits `ReportingView`; a page that has child tabs of its own inherits
   `TabbedView`.

   ```python
   # src/activeControlBeamPlate/ui/plate/exampleSensorView.py
   from activeControlBeamPlate.ui.widgets.reportingView import ReportingView


   class ExampleSensorView(ReportingView):
       def __init__(self, parent=None):
           super().__init__(parent)
           ...  # widgets and layout only; calculations go in services/
   ```

2. **Add it** in the `__init__` of the view it sits under, one line per tab, in the order the
   tabs should appear. For a third-level tab under Plate > Sensing:

   ```python
   # src/activeControlBeamPlate/ui/plate/plateSensingView.py
   self.addPage("Example Sensor", ExampleSensorView())
   ```

   A tab whose content is fields or a drawing rather than more tabs, such as Beam >
   Configuration > Parameters, can instead change its base class from `TabbedView` to `ReportingView` and
   lay its fields out in `__init__`.

3. **Test it** under `tests/testUi/`, and the service behind it under `tests/testServices/`.

That is the whole step. Nothing is registered anywhere else, and the main window is not touched.

### What `TabbedView` settles for every page

- **The highlight.** Its tab control is always `FullWidthTabWidget`, so a new level is marked
  like every other without any styling code. Never build a bare `QTabWidget`:
  `testEveryTabControlInTheWindowIsHighlighted` searches the whole window and fails on one.
- **Status and failures.** A page calls `reportStatus(...)` or `reportError(title, message)` and
  the message climbs through every level to the window — status to the bar, failures to a
  dialog. A page is never connected to the window by hand.
- **The empty state.** A view with no pages shows its `emptyText` instead of an empty frame, and
  swaps to the tabs when the first page is added.

## Startup

Starting takes a second or two, and longer the first time after a restart, while Windows reads
the models and Qt from disk. A splash screen covers the wait: `main.py` puts it up before it
imports the main window, reports each step on it (loading the models, building the tabs) and
takes it down as the window appears. It is a frameless window of our own
(`ui/splashScreen.py`), the same as 26structuralVibration's, rather than Qt's `QSplashScreen`,
which was slow to appear there. It carries the app's icon and name.

Set `ACTIVE_CONTROL_BEAM_PLATE_NO_SPLASH=1` to start straight into the window, with no splash
screen.

## App icon

The icon is the thesis in one picture: a beam bent in its first mode on two supports, with an
amber piezoceramic actuator at its middle, and behind it, faint, the much larger bending of the
same beam before control. It sits on a deep blue-teal tile, so it is not mistaken for the group's
indigo apps. It is drawn in code, the way 26wagerBook's is: `tools/makeIcons.py` paints it
separately at each size from 16 to 256 px - small sizes drop the faint band and the supports
rather than shrinking them to mush - and packs them into
`src/activeControlBeamPlate/resources/activeControlBeamPlate.ico`, with a 1024 px PNG beside it.

Startup sets it on every window and gives the app its own Windows taskbar ID,
`Charette-AI-Group.ActiveControlBeamPlate`, so a window started by `pythonw.exe` (as
`runApp.cmd` does) is not filed under Python with Python's icon. To redraw it after changing the
design:

```powershell
python tools/makeIcons.py
```

A test fails if the drawing was changed and the icon not redrawn.

## Screenshots

`tools/captureScreenshots.py` photographs every tab as the app draws it, for the app's section
of [charette-ai-group.github.io/web/academicApps.html](https://charette-ai-group.github.io/web/academicApps.html):

```powershell
python tools/captureScreenshots.py                 # every tab, dark theme
python tools/captureScreenshots.py --theme light
python tools/captureScreenshots.py --list          # the tabs, and the file each becomes
python tools/captureScreenshots.py beamActuation plateActuation
```

One PNG per tab lands in `dist/screenshots/<theme>/`, named after the tab's path
(`beamActiveControlSideView.png`), 1440 px wide; all of them take about a minute and a half.
The window is built against a throwaway settings file, so your own settings are never read or
changed and the pictures show the thesis's configurations. It is drawn with the real Windows
style but never appears on screen, and grows until each page stops scrolling. The tabs come from
the window's own tab tree, so a new tab is photographed with no change to the tool. Its docstring
has the details.

## Structure

| Layer | Folder | Purpose |
|-------|--------|---------|
| Entry | `src/activeControlBeamPlate/main.py` | Start `QApplication`, put up the splash, then import and show the main window |
| | `src/activeControlBeamPlate/ui/splashScreen.py` | The splash screen shown while the app loads |
| | `src/activeControlBeamPlate/selftest.py` | `--selftest`: what the build runs to prove the bundle starts and computes |
| Config | `src/activeControlBeamPlate/appConfig.py` | Paths, defaults, app metadata |
| UI | `src/activeControlBeamPlate/ui/mainWindow.py` | Menus, status bar, hosts the Beam / Plate switch |
| | `src/activeControlBeamPlate/ui/structureTabsView.py` | The Beam / Plate switch |
| | `src/activeControlBeamPlate/ui/beam/` | The Beam tab and its Configuration, Actuation, Sensing and Active Control tabs |
| | `src/activeControlBeamPlate/ui/plate/` | The Plate tab and its Configuration, Actuation, Sensing and Active Control tabs |
| | `src/activeControlBeamPlate/ui/widgets/tabbedView.py` | `TabbedView`, the building block described above |
| | `src/activeControlBeamPlate/ui/widgets/fullWidthTabWidget.py` | The highlighted tab control every level uses |
| | `src/activeControlBeamPlate/ui/widgets/tabStyling.py`, `ui/tabTheme.py` | How the open tab is marked, and the accent colours |
| | `src/activeControlBeamPlate/ui/beam/beamActuationView.py` | Beam > Actuation |
| | `src/activeControlBeamPlate/ui/beam/beamResponseBox.py` | Its Mean Square Velocity group: the graph, P and Q |
| | `src/activeControlBeamPlate/ui/beam/beamSensingView.py` | Beam > Sensing: Shaped PVDF Sensor, Surface Strains and PVDF Sensor Output |
| | `src/activeControlBeamPlate/ui/beam/beamSurfaceStrainsView.py` | The Surface Strains tab |
| | `src/activeControlBeamPlate/ui/beam/beamSensingBox.py` | Its group: the sensor's voltage and its two parts (Figure 2.12) |
| | `src/activeControlBeamPlate/ui/widgets/workBox.py` | What every graph group shares, beam or plate: working out off the interface thread, a moment after a change |
| | `src/activeControlBeamPlate/ui/beam/beamWorkBox.py` | The beam's graph groups: a work box that names Beam > Actuation's P and Q |
| | `src/activeControlBeamPlate/ui/beam/beamShapedPvdfSensorView.py` | The Shaped PVDF Sensor tab: strain × filter = filtered strain (Figures 3.3-3.6) |
| | `src/activeControlBeamPlate/ui/beam/beamPvdfSensorOutputView.py` | The PVDF Sensor Output tab: its Beam and Signal popups |
| | `src/activeControlBeamPlate/ui/beam/beamActiveControlView.py` | The Active Control tab: Acoustic Radiation and Side View |
| | `src/activeControlBeamPlate/ui/beam/beamAcousticRadiationView.py` | The Acoustic Radiation tab: its Beam popup; works out only once shown |
| | `src/activeControlBeamPlate/ui/beam/beamActiveControlBox.py` | Its group: efficiencies, power, velocity, volume displacements (Figures 4.2-4.6), two by two or stacked |
| | `src/activeControlBeamPlate/ui/beam/beamSideView.py` | The Side View tab: its Beam, Frequency and Thesis Example popups; works out only once shown |
| | `src/activeControlBeamPlate/ui/beam/beamSideViewBox.py` | Its group: the table of levels, the pressure and the deflection (Figures 4.17-4.22) |
| | `src/activeControlBeamPlate/ui/widgets/polarPressureView.py` | Levels over a quarter circle above a baffled beam, or a half circle above a plate, drawn with its ends, with a cursor |
| | `src/activeControlBeamPlate/ui/widgets/contourMapView.py` | A field over a rectangle as filled contour bands about zero, with a scale, outlines and a cursor |
| | `src/activeControlBeamPlate/ui/widgets/responsiveGrid.py` | Widgets two by two when there is room, one above another when not |
| | `src/activeControlBeamPlate/ui/beam/beamPvdfOutputBox.py` | Its Sensor Output group: the two films' voltages (Figure 3.9) and the volume displacement they read (Figure 3.12) |
| | `src/activeControlBeamPlate/ui/widgets/lineChartView.py` | A line graph of one to five curves, any of them left out, on a log or a linear scale, in the window's colours (QtCharts); or the outline of one shape, its edges drawn alike |
| | `src/activeControlBeamPlate/ui/widgets/chartCursor.py` | Its cursor: a line, a dot on each curve and a label with the values |
| | `src/activeControlBeamPlate/ui/beam/beamMaterialsBox.py` | The Materials group of Beam > Parameters |
| | `src/activeControlBeamPlate/ui/beam/beamSupportsBox.py` | The End Supports group of Beam > Parameters |
| | `src/activeControlBeamPlate/ui/widgets/scientificSpinBox.py` | A number box that reads and writes `1e12`, stepping by tens |
| | `src/activeControlBeamPlate/ui/widgets/figureView.py` | A page showing one thesis figure with its caption, a key to its symbols if it has one, and a key to its French labels; all three Schematic tabs are one |
| | `src/activeControlBeamPlate/ui/widgets/scaledImageView.py` | An image scaled to fit its page, for the thesis figures; line art can follow the theme |
| | `src/activeControlBeamPlate/resources/beamSchematic.png` | Figure 2.1, cropped from page 21 of `PhD thesis.pdf` at 600 dpi |
| | `src/activeControlBeamPlate/resources/plateSchematic.png` | Figure 5.1, cropped from page 110 the same way |
| | `src/activeControlBeamPlate/resources/plateSensorSchematic.png` | Figure 6.3, cropped from page 135 the same way |
| | `src/activeControlBeamPlate/resources/plateSetup{Front,Back}Diagram.png` | Figure 6.6's two diagrams, cropped from page 144 of `PhD thesis_EN.pdf` at 600 dpi |
| | `src/activeControlBeamPlate/resources/plateSetup{Front,Back}Photo.png` | Figure 6.6's two photos, the thesis's own 288-pixel scans, rendered from the page as placed: the PDF stores them upside down |
| | `src/activeControlBeamPlate/ui/plate/plateSetupFigureView.py` | Figure 6.6 in one row under Figure 5.1: front and back, each a diagram and a photo |
| | `src/activeControlBeamPlate/resources/activeControlBeamPlate.ico`, `.png` | The app icon, drawn by `tools/makeIcons.py` |
| | `src/activeControlBeamPlate/ui/plate/plateParametersView.py`, `plateEdgesBox.py` | Plate > Parameters: Table 5.1 and the Edge Supports group |
| | `src/activeControlBeamPlate/ui/plate/plateActuationView.py` | Plate > Actuation: the driven actuator, the voltage and the band |
| | `src/activeControlBeamPlate/ui/plate/plateSensingView.py` | Plate > Sensing: Schematic and Volume Displacement |
| | `src/activeControlBeamPlate/ui/plate/plateSensorSchematicView.py` | Its Schematic tab: Figure 6.3 and the key to its symbols |
| | `src/activeControlBeamPlate/ui/plate/plateVolumeDisplacementView.py` | Its Volume Displacement tab: the Plate popup and the strips' inputs |
| | `src/activeControlBeamPlate/ui/plate/plateActiveControlView.py` | Plate > Active Control: Acoustic Radiation and Structure Views |
| | `src/activeControlBeamPlate/ui/plate/plateAcousticRadiationView.py` | Its Acoustic Radiation tab: its Plate popup; works out only once shown |
| | `src/activeControlBeamPlate/ui/plate/plateControlBox.py` | Its group: modal radiation efficiencies and radiated power before and after control (Figures 7.1 and 7.2) |
| | `src/activeControlBeamPlate/ui/plate/plateStructureViewsView.py` | Its Structure Views tab: the Plate, Frequency and Thesis Example popups; works out only once shown |
| | `src/activeControlBeamPlate/ui/plate/plateStructureViewBox.py` | Its group: the levels, the pressure over a half circle and the displacement maps (Figures 7.16-7.31) |
| | `src/activeControlBeamPlate/ui/plate/plateVolumeSensorBox.py` | Its group: the two strips' shapes and their signal against the volume displacement (Figure 6.4) |
| | `src/activeControlBeamPlate/ui/plate/plateResponseBox.py` | Its group: the two graphs of Figures 5.2 and 5.3, P and Q |
| | `src/activeControlBeamPlate/ui/widgets/reportingView.py` | Base for a page that reports status and failures |
| | `src/activeControlBeamPlate/ui/dialogs/` | About and error dialogs |
| Models | `src/activeControlBeamPlate/models/beamGeometry.py` | `BeamGeometry`: the dimensions of Figure 2.1, defaulting to Table 2.2 |
| | `src/activeControlBeamPlate/models/beamMaterials.py` | `BeamMaterials`: Table 2.2's densities, Young's moduli and piezoelectric constants |
| | `src/activeControlBeamPlate/models/beamSupports.py` | `BeamSupports`: the six complex end springs, defaulting to free ends |
| Services | `src/activeControlBeamPlate/services/beamGeometryService.py` | Checks the beam dimensions, and saves and loads them |
| | `src/activeControlBeamPlate/services/springDamping.py` | Loss-factor damping of support springs, shared by beam ends and plate edges |
| | `src/activeControlBeamPlate/services/plateEdgeConditions.py` | The recommended plate edge springs for Free / Simply Supported / Clamped, and whether all four are simply supported; the Ritz check behind 10<sup>6</sup> is in its docstring |
| | `src/activeControlBeamPlate/services/beamEndConditions.py` | The recommended end springs for Free / Pinned / Roller / Clamped, and loss-factor damping; why 10<sup>6</sup> is in its docstring |
| | `src/activeControlBeamPlate/models/beamActuation.py` | `BeamActuation` and `Excitation`: how the beam is driven |
| | `src/activeControlBeamPlate/models/shapedSensor.py` | `SensorBeam` and `ShapedSensorChoice`: the beam and odd mode the Shaped PVDF Sensor tab shows |
| | `src/activeControlBeamPlate/models/activeControl.py` | `ControlBeam` and `ActiveControlChoice`: which beam Acoustic Radiation shows |
| | `src/activeControlBeamPlate/models/sideView.py` | `ThesisExample`, the six examples, and `SideViewChoice`: the beam and frequency Side View shows |
| | `src/activeControlBeamPlate/models/pvdfOutput.py` | `OutputBeam`, `SignalMethod`, `PvdfOutputChoice`, `Table32` and `Table34`: what the PVDF Sensor Output tab compares |
| | `src/activeControlBeamPlate/services/beamActuationService.py` | Checks the actuation (band, voltage, a symmetric actuator on the sensor), and saves and loads it |
| | `src/activeControlBeamPlate/services/acpaModel.py` | The A.C.P.A. model: eq. 2.29 assembled and solved with polynomials; the derivation is in its docstring |
| | `src/activeControlBeamPlate/services/beamResponseService.py` | The mean square velocity over the band, from the tabs' values |
| | `src/activeControlBeamPlate/services/beamSensingService.py` | The sensor's voltage and its axial and transverse parts over the band |
| | `src/activeControlBeamPlate/services/shapedSensorService.py` | The volume displacement sensor's shape and the modes' strains (section 3.2), and the tab's saved choices |
| | `src/activeControlBeamPlate/services/thesisBeams.py` | Table 3.2's and Table 3.4's beams, layer by layer, driven by either actuator or bare |
| | `src/activeControlBeamPlate/services/radiationService.py` | The power a baffled beam radiates, the pressure it radiates in its own plane, its radiation efficiency and mean square velocity (section 4.2) |
| | `src/activeControlBeamPlate/services/activeControlService.py` | Volume displacement control (eq. 4.19) and Figures 4.2-4.6's curves |
| | `src/activeControlBeamPlate/services/sideViewService.py` | One frequency before and after control: the deflection, the far-field pressure and the levels (section 4.5) |
| | `src/activeControlBeamPlate/services/pvdfOutputService.py` | Two shaped films' voltages on one beam, by eq. 3.14 and eq. 3.10, and the volume displacement (sections 3.3.2 and 3.4) |
| | `src/activeControlBeamPlate/services/responseWorker.py` | Runs any of them off the interface thread, beam or plate |
| | `src/activeControlBeamPlate/services/beamMaterialsService.py` | Checks the beam materials, and saves and loads them |
| | `src/activeControlBeamPlate/services/beamSupportsService.py` | Checks the end springs, and saves and loads them |
| | `src/activeControlBeamPlate/models/plateConfiguration.py` | `PlateConfiguration`: the plate, its two actuators and its edge springs, defaulting to Table 5.1 |
| | `src/activeControlBeamPlate/services/plateConfigurationService.py` | Checks the plate configuration, saves and loads it, and gives Table 5.1 simply supported |
| | `src/activeControlBeamPlate/models/plateActuation.py` | `PlateActuation` and `DrivenActuator`: how Plate > Actuation drives the plate |
| | `src/activeControlBeamPlate/services/plateActuationService.py` | Checks the plate's actuation, and saves and loads it |
| | `src/activeControlBeamPlate/services/paepModel.py` | The P.A.E.P. model: eq. 5.10 assembled with Legendre polynomials and solved through its modes, with or without the actuators; the energies are in its docstring |
| | `src/activeControlBeamPlate/services/staticPlateModel.py` | The static model of Kim et al. (eqs. 5.15-5.17): a simply supported plate, a sum over its modes |
| | `src/activeControlBeamPlate/services/plateResponseService.py` | Both models' mean square velocity and volume displacement over the band (Figures 5.2 and 5.3) |
| | `src/activeControlBeamPlate/models/plateVolumeSensor.py` | `PlateVolumeSensor`, `SensorPlate` and `PvdfFilm`: the strips Plate > Sensing > Volume Displacement shapes |
| | `src/activeControlBeamPlate/services/plateStripSensor.py` | The strips' design (eq. 6.22) on P.A.E.P. modes, and their real charge (eqs. 6.13, 6.18) |
| | `src/activeControlBeamPlate/services/plateVolumeSensorService.py` | Table 5.3's clamped plate, the strips' checks and settings, and Figure 6.4 over the band |
| | `src/activeControlBeamPlate/models/plateActiveControl.py` | `ControlPlate` and `PlateControlChoice`: which plate Plate > Active Control > Acoustic Radiation shows |
| | `src/activeControlBeamPlate/services/plateRadiation.py` | The power a baffled plate radiates, its far-field pressure in the plane x = 0 and its radiation efficiency (section 7.2), from tabulated transforms of the Legendre polynomials |
| | `src/activeControlBeamPlate/models/plateStructureView.py` | `PlateExample`, section 7.5's frequencies and figures, and `PlateStructureChoice` |
| | `src/activeControlBeamPlate/services/plateStructureViewService.py` | One frequency before and after control: the displacement maps, the pressure in the plane x = 0 and the levels (section 7.5) |
| | `src/activeControlBeamPlate/services/contourLines.py` | Contour levels about zero and their lines by marching squares |
| | `src/activeControlBeamPlate/services/plateActiveControlService.py` | The secondary voltage that cancels the volume displacement (section 7.3), Figures 7.1 and 7.2, and the choice's settings |
| | `src/activeControlBeamPlate/services/flatValues.py` | Nested dataclasses as flat `a/b/c` keys and back: one name for a setting and its input |
| | `src/activeControlBeamPlate/services/windowStateService.py` | Saves and loads the window's position and open tabs |
| | `src/activeControlBeamPlate/services/` | Business logic (no Qt widgets) |
| Models | `src/activeControlBeamPlate/models/` | Plain Python data types |

See `AGENTS.md` for architecture and naming conventions (for you and AI agents).

## License

[MIT](LICENSE), copyright Charette AI Group, LLC. The installer shows it before installing.

---
*Created from the Qt App Template.*
