"""Own GUI controls in a separate Kodi script, not the add-on service."""
import sqlite3
import time
from pathlib import Path
import xbmc
import xbmcvfs
from resources.lib.lease import renderer_lease

def main():
    lease=xbmcvfs.translatePath('special://temp/tiredeye-renderer.db')
    heartbeat=Path(lease).with_suffix('.heartbeat')
    try:
        with renderer_lease(lease) as acquired:
            if not acquired:
                return
            from resources.lib.runtime import run
            stamp=heartbeat.stat().st_mtime_ns
            last_seen=time.monotonic()
            def should_stop():
                nonlocal stamp,last_seen
                now=time.monotonic()
                try:observed=heartbeat.stat().st_mtime_ns
                except FileNotFoundError:observed=None
                if observed is not None and observed!=stamp:
                    stamp,last_seen=observed,now
                # Read only the heartbeat here, not a Kodi GUI or JSON-RPC
                # method that could be blocked during application shutdown.
                return now-last_seen>=1.6
            run(should_stop)
    except ImportError:
        xbmc.log('TiredEye could not load its Kodi image library.',xbmc.LOGERROR)
    except (OSError,sqlite3.Error) as exc:
        xbmc.log(f'TiredEye renderer stopped ({type(exc).__name__}).',xbmc.LOGWARNING)

if __name__=='__main__':
    main()
