"""Single Kodi 20 renderer ownership without synchronous removal on stop.

Kodi hides each retired image using its condition. When the service next
visits that window it removes the retired image only if Kodi still reports
our exact unique texture directory. Window properties are session-local.
"""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import xbmc
import xbmcgui

GENERATION = "local.tiredeye.generation"
ACTIVE = "local.tiredeye.active"
OWNED = "local.tiredeye.retired."

class OverlayOwner:
    def __init__(self, home, temp, badge):
        self.home = home
        self.root = Path(temp)
        self._marker = TemporaryDirectory(prefix="tiredeye-owner-", dir=temp)
        self.directory = self._marker.name
        token = Path(self.directory).name
        self.badge = str(Path(self.directory) / "badge.png")
        shutil.copyfile(badge, self.badge)
        self.home.setProperty(GENERATION, token)
        self.condition = (
            "System.AddonIsEnabled(script.tiredeye) + "
            f"String.IsEqual(Window(Home).Property({GENERATION}),{token})"
        )

    def bind(self, window_id, control, directory):
        self.home.setProperty(OWNED + str(window_id), f"{control.getId()}:{directory}")
        control.setVisibleCondition(self.condition)

    def forget(self, window_id):
        self.home.clearProperty(OWNED + str(window_id))

    def reclaim(self, window_id):
        record = self.home.getProperty(OWNED + str(window_id))
        if not record:
            return
        self.forget(window_id)
        ident, _, directory = record.partition(":")
        path = Path(directory)
        if (not ident.isdecimal() or not 1 <= int(ident) <= 65535
                or path.parent != self.root
                or not path.name.startswith(("focus-plot-", "tiredeye-owner-"))):
            return
        try:
            # InfoLabel resolves in the active window. Confirm both its
            # window ID and exact texture parent before touching a control.
            active = xbmcgui.getCurrentWindowId()
            dialog = xbmcgui.getCurrentWindowDialogId()
            if window_id not in (active, dialog):
                return
            texture = xbmc.getInfoLabel(f"Control.GetLabel({int(ident)})")
            if not texture or Path(texture).parent != path:
                return
            window = xbmcgui.Window(window_id)
            control = window.getControl(int(ident))
            if isinstance(control, xbmcgui.ControlImage):
                window.removeControl(control)
        except (RuntimeError, ValueError):
            # A skin/window can disappear between the lookups.
            return

    def close(self):
        # Kodi may be waiting for the service from its GUI thread. Don't
        # synchronously remove controls or clear properties on that path.
        xbmc.executebuiltin(f"ClearProperty({GENERATION},home)")
        xbmc.executebuiltin(f"ClearProperty({ACTIVE},home)")
        self._marker.cleanup()
