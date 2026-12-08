"""Screenshot every tab of Active Control Beam & Plate, as the app itself draws it.

For the app's section of charette-ai-group.github.io/web/academicApps.html, and
anywhere else a picture of the real window is wanted.

    python tools/captureScreenshots.py                 every tab, in the dark theme
    python tools/captureScreenshots.py --theme light
    python tools/captureScreenshots.py --list          the tabs, and the file each becomes
    python tools/captureScreenshots.py beamActiveControlSideView plateActuation

Writes one PNG for each tab that holds a page into ``dist/screenshots/<theme>/``,
which git ignores, named after the tab's path: Beam > Active Control > Side View
becomes ``beamActiveControlSideView.png``. Every tab takes a minute or two; the
Active Control tabs are the slow ones.

How, and why:

- **Never your settings.** The window is built against a throwaway settings
  file, as ``--selftest`` does. A screenshot should show the thesis's
  configurations rather than whatever was last typed in, and taking one must
  not change what the app reopens with.
- **The real look, with nothing on screen.** It draws on the Windows platform,
  not offscreen: offscreen falls back to Qt's generic Fusion style, which is
  not what the app looks like. The window is flagged ``WA_DontShowOnScreen``,
  so it never appears on the desktop.
- **Every tab, from the window itself.** The tabs are found by walking the
  window's own tab tree rather than read from a list, so a tab added later is
  captured without touching this file, and a renamed one cannot end up saved
  under its old name. A tab that will not open is reported, not photographed.
- **Finished graphs only.** Before each grab it waits until no graph is waiting
  to be worked out or being worked out, then a little longer, for the charts to
  finish drawing.
- **Nothing cut off.** The window grows until the open page stops scrolling,
  so a tall page is shot whole rather than down to its scroll bar.
- **Logical pixels.** Saved at the window's own size, 1440 px wide, rather than
  in the screen's device pixels (2160 px at 150 % scaling): plenty for a web
  page, and less than half the weight. ``--device-pixels`` keeps them all.

The website's copies were taken this way and keep these names; they were then
reduced to a 256-colour palette, so a fresh set replaces them file for file.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
import time
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo / "src"))
outputRoot = repo / "dist" / "screenshots"

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtWidgets import QApplication, QMainWindow, QScrollArea  # noqa: E402

from activeControlBeamPlate import appConfig  # noqa: E402
from activeControlBeamPlate.services.windowStateService import tabPath  # noqa: E402
from activeControlBeamPlate.ui.widgets import workBox  # noqa: E402
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView  # noqa: E402

windowWidth = 1440
windowHeight = 900  # where every tab starts; each grows it as far as its page needs
maxHeight = 2400
quietSeconds = 2.0  # idle this long after the last calculation before a grab
timeoutSeconds = 120.0


def contentTabs(view: TabbedView, path: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
    """Every tab that holds a page rather than more tabs, as the titles down to it."""
    tabs: list[tuple[str, ...]] = []
    for index in range(view.tabs.count()):
        titles = (*path, view.tabs.tabText(index))
        page = view.tabs.widget(index)
        if isinstance(page, TabbedView) and page.tabs.count():
            tabs += contentTabs(page, titles)
        else:
            tabs.append(titles)
    return tabs


def fileName(titles: tuple[str, ...]) -> str:
    """Beam > Active Control > Side View is beamActiveControlSideView, in the repo's camelCase."""
    words = re.findall(r"[A-Za-z0-9]+", " ".join(titles))
    return words[0].lower() + "".join(word[0].upper() + word[1:].lower() for word in words[1:])


def openTabsFor(titles: tuple[str, ...]) -> dict[str, str]:
    """The open-tab state that shows this tab: its title, and every title above it."""
    state: dict[str, str] = {}
    path = ""
    for title in titles:
        state[path] = title
        path = tabPath(path, title)
    return state


def isOpen(window: QMainWindow, titles: tuple[str, ...]) -> bool:
    current = window.structureTabs.openTabs()
    return all(current.get(path) == title for path, title in openTabsFor(titles).items())


def busy(window: QMainWindow) -> bool:
    """Whether any graph is waiting to be worked out, or being worked out."""
    boxes = window.findChildren(workBox.WorkBox)
    return bool(workBox.runningWorkers) or any(
        box.timer.isActive() or box.worker is not None for box in boxes
    )


def settle(app: QApplication, window: QMainWindow, quiet: float = quietSeconds) -> bool:
    """Run the event loop until nothing has been worked out for `quiet` seconds."""
    start = time.monotonic()
    idleSince = None
    while time.monotonic() - start < timeoutSeconds:
        app.processEvents()
        time.sleep(0.03)
        if busy(window):
            idleSince = None
        elif idleSince is None:
            idleSince = time.monotonic()
        elif time.monotonic() - idleSince >= quiet:
            return True
    return False


def overflow(window: QMainWindow) -> int:
    """How far the open page would still have to scroll, in pixels."""
    areas = (area for area in window.findChildren(QScrollArea) if area.isVisible())
    return max((area.verticalScrollBar().maximum() for area in areas), default=0)


def fitHeight(app: QApplication, window: QMainWindow) -> None:
    """Grow the window until the open page no longer scrolls."""
    window.resize(windowWidth, windowHeight)
    settle(app, window, quiet=0.6)
    for _ in range(6):
        extra = overflow(window)
        if not extra or window.height() >= maxHeight:
            return
        window.resize(windowWidth, min(maxHeight, window.height() + extra + 8))
        settle(app, window, quiet=0.6)


def capture(
    app: QApplication,
    window: QMainWindow,
    titles: tuple[str, ...],
    outDir: Path,
    devicePixels: bool,
) -> tuple[Path, QImage, bool]:
    """Open the tab, wait for its graphs, and save the window. False if it never settled."""
    window.structureTabs.restoreOpenTabs(openTabsFor(titles))
    if not isOpen(window, titles):
        raise LookupError(f"{' > '.join(titles)} would not open")
    finished = settle(app, window)
    fitHeight(app, window)
    finished = settle(app, window) and finished
    image = window.grab().toImage()
    if not devicePixels and image.width() != window.width():
        image = image.scaledToWidth(window.width(), Qt.TransformationMode.SmoothTransformation)
        image.setDevicePixelRatio(1.0)
    path = outDir / f"{fileName(titles)}.png"
    image.save(str(path))
    return path, image, finished


def finish(window: QMainWindow, code: int) -> int:
    """A calculation left running into interpreter shutdown crashes the exit, so wait for it."""
    for box in window.findChildren(workBox.WorkBox):
        box.waitForWork(10000)
    window.close()
    return code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="*", help="only these tabs, by file name (see --list)")
    parser.add_argument("--theme", choices=("dark", "light"), default="dark")
    parser.add_argument("--list", action="store_true", help="list the tabs and their file names")
    parser.add_argument(
        "--device-pixels",
        action="store_true",
        help="keep the screen's full resolution instead of the window's own size",
    )
    parser.add_argument("--out", type=Path, help="folder to write to (dist/screenshots/<theme>)")
    arguments = parser.parse_args()

    # Before any QApplication exists: offscreen would paint Fusion, not the app's own style.
    os.environ.pop("QT_QPA_PLATFORM", None)
    # Before the window exists: it must read and write a throwaway file, never the user's.
    scratch = Path(tempfile.mkdtemp(prefix="activeControlBeamPlateScreenshots"))
    appConfig.settingsFile = scratch / "settings.ini"

    from activeControlBeamPlate.main import setAppIdentity
    from activeControlBeamPlate.services import themeService
    from activeControlBeamPlate.ui.mainWindow import MainWindow

    app = QApplication.instance() or QApplication(sys.argv[:1])
    setAppIdentity(app)
    themeService.applyTheme(arguments.theme)
    window = MainWindow()
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    window.resize(windowWidth, windowHeight)
    window.show()
    settle(app, window)

    tabs = contentTabs(window.structureTabs)
    if arguments.list:
        for titles in tabs:
            print(f"{fileName(titles):44} {' > '.join(titles)}")
        return finish(window, 0)

    unknown = sorted(set(arguments.names) - {fileName(titles) for titles in tabs})
    if unknown:
        print(f"No such tab: {', '.join(unknown)}. See --list.")
        return finish(window, 2)
    wanted = set(arguments.names)
    chosen = [titles for titles in tabs if not wanted or fileName(titles) in wanted]

    outDir = arguments.out or outputRoot / arguments.theme
    outDir.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []
    for titles in chosen:
        try:
            path, image, finished = capture(app, window, titles, outDir, arguments.device_pixels)
        except LookupError as error:
            problems.append(str(error))
            print(f"  FAILED   {error}")
            continue
        state = "ok     " if finished else "TIMEOUT"
        print(f"  {state}  {path.name:46} {image.width()}x{image.height()}")
        if not finished:
            problems.append(f"{path.name}: still working out after {timeoutSeconds:.0f} s")

    print(f"\n{len(chosen) - len(problems)} of {len(chosen)} screenshots written to {outDir}")
    for problem in problems:
        print(f"  - {problem}")
    return finish(window, 1 if problems else 0)


if __name__ == "__main__":
    raise SystemExit(main())
