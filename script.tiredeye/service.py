"""Launch the renderer without owning any Kodi GUI controls."""
from pathlib import Path
import sqlite3
import xbmc
import xbmcvfs
from resources.lib.lease import renderer_lease

def main():
    mon=xbmc.Monitor()
    lease=xbmcvfs.translatePath('special://temp/tiredeye-renderer.db')
    heartbeat=Path(lease).with_suffix('.heartbeat')
    path=str(Path(__file__).with_name('renderer.py'))
    try:
        while not mon.abortRequested():
            heartbeat.touch()
            with renderer_lease(lease) as available:
                pass
            if available and not mon.abortRequested():
                xbmc.executebuiltin(f'RunScript("{path}")')
            # The previous renderer may still be cleaning up after re-enable.
            # Retry only after its lease is available, without touching the GUI.
            if mon.waitForAbort(.45):
                break
    except (OSError,sqlite3.Error) as exc:
        xbmc.log(f'TiredEye renderer lease unavailable ({type(exc).__name__}).',xbmc.LOGWARNING)

if __name__=='__main__':
    main()
