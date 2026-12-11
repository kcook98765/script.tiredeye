"""Own GUI controls in a separate Kodi script, not the add-on service."""
import json
import sqlite3
import time
import xbmc
import xbmcvfs
from resources.lib.lease import renderer_lease

STATE_QUERY='{"jsonrpc":"2.0","id":1,"method":"Addons.GetAddonDetails",' \
            '"params":{"addonid":"script.tiredeye","properties":["enabled"]}}'

def kodi_enabled():
    result=json.loads(xbmc.executeJSONRPC(STATE_QUERY))
    return result.get('result',{}).get('addon',{}).get('enabled') is True

def main():
    lease=xbmcvfs.translatePath('special://temp/tiredeye-renderer.db')
    try:
        with renderer_lease(lease) as acquired:
            if not acquired or not kodi_enabled():
                return
            from resources.lib.runtime import run
            disabled_since=None
            checked_at=float('-inf')
            def should_stop():
                nonlocal disabled_since,checked_at
                now=time.monotonic()
                if now-checked_at>=.15:
                    checked_at=now
                    if kodi_enabled():
                        disabled_since=None
                    elif disabled_since is None:
                        disabled_since=now
                # Rapid re-enable leaves the single existing renderer in place.
                # Settled disable lets the renderer clean up on its own thread.
                return disabled_since is not None and now-disabled_since>=.6
            run(should_stop)
    except ImportError:
        xbmc.log('TiredEye could not load its Kodi image library.',xbmc.LOGERROR)
    except (sqlite3.Error,ValueError) as exc:
        xbmc.log(f'TiredEye renderer stopped ({type(exc).__name__}).',xbmc.LOGWARNING)

if __name__=='__main__':
    main()
