"""Own the overlay lifetime and navigation/inactivity policy."""
import time
import xbmc
import xbmcgui
import xbmcvfs
from .settings import ADDON, TIMEOUTS
from .overlay import Panel, BADGE, BADGE_BOUNDS, bounds, corner_rect, detach
from .selection import focus, snapshot
from .policy import post_scroll_seconds

FLAG="local.tiredeye.active"

def run(should_stop, *, nexus=False):
    owner=xbmcgui.Window(10000)
    mon=xbmc.Monitor()
    current=None;shown=None;badge=None;badge_window=None;badge_id=None
    last_snapshot=None
    sleeping=False;rearming=False
    changed=time.monotonic()
    root=xbmcvfs.translatePath('special://temp/')
    keeper = None
    if nexus:
        from .nexus_overlay import OverlayOwner
        keeper = OverlayOwner(owner, root, BADGE)
    try:
        while not mon.abortRequested():
            interval=.04 if current and current.animating else .08 if shown or badge else .12
            if mon.waitForAbort(interval) or should_stop():break
            enabled=ADDON.getSettingBool('lens_enabled')
            if enabled and not owner.getProperty(FLAG):
                if ADDON.getSettingBool('verbose'):xbmc.log('TiredEye enabled.',xbmc.LOGINFO)
                owner.setProperty(FLAG,'1')
            elif not enabled and owner.getProperty(FLAG):
                if ADDON.getSettingBool('verbose'):xbmc.log('TiredEye disabled.',xbmc.LOGINFO)
                owner.clearProperty(FLAG)
            f=focus() if enabled else None
            corner=ADDON.getSettingInt('overlay_corner')
            now=time.monotonic()
            observed=snapshot() if enabled else None
            if observed!=last_snapshot:
                changed=now
                last_snapshot=observed
            delay=max(1,min(5,ADDON.getSettingInt('settle_delay')+1))
            use_badge=ADDON.getSettingBool('settle_before_reading')
            index=ADDON.getSettingInt('display_timeout')
            timeout=TIMEOUTS[index] if 0<=index<len(TIMEOUTS) else 0
            finish_scroll=bool(timeout and ADDON.getSettingBool('finish_scroll_before_minimize'))
            if not timeout or not enabled:
                sleeping=False;rearming=False
            if sleeping and not xbmc.getCondVisibility('System.IdleTime(1)'):
                # Only fresh Kodi input wakes the lens, not a refreshed
                # widget or changing metadata while nobody uses the remote.
                sleeping=False;rearming=True;changed=now
            wait_for_pause=use_badge or rearming
            quiet=(not wait_for_pause or xbmc.getCondVisibility(f'System.IdleTime({delay})'))
            quiet=quiet and now-changed >= (delay if wait_for_pause else .20)
            end_hold=post_scroll_seconds(ADDON.getSettingInt('post_scroll_hold')) if finish_scroll else 0
            if current and current.auto_minimize_due(now,timeout,finish_scroll,end_hold):
                # Natural timeout, not an input-triggered collapse.
                if (f,corner)==shown and (not wait_for_pause or quiet):
                    sleeping=True
            if current and ((f,corner)!=shown or not quiet or sleeping):
                current.close()
                if keeper:keeper.forget(shown[0][0])
                current=None;shown=None
            wait_id=((f[0],corner) if f is not None and
                     (sleeping or (wait_for_pause and not quiet)) else None)
            if badge is not None and wait_id!=badge_id:
                detach(badge_window,badge)
                if keeper:keeper.forget(badge_id[0])
                badge=None;badge_window=None;badge_id=None
            if wait_id is not None and badge is None:
                if keeper:keeper.reclaim(wait_id[0])
                badge_window=xbmcgui.Window(wait_id[0])
                badge=xbmcgui.ControlImage(*bounds(badge_window,corner_rect(BADGE_BOUNDS,corner)),keeper.badge if keeper else BADGE)
                badge_window.addControl(badge)
                if keeper:keeper.bind(wait_id[0], badge, keeper.directory)
                badge_id=wait_id
            if current:
                current.tick(finish_scroll=finish_scroll)
            elif f is not None and quiet and not sleeping:
                if keeper:keeper.reclaim(f[0])
                current=Panel(xbmcgui.Window(f[0]),f,root,animate=wait_for_pause,corner=corner)
                if keeper:keeper.bind(f[0], current.ctrl, current.path.name)
                shown=(f,corner)
                rearming=False
    except Exception as exc:
        xbmc.log(f"TiredEye paused after {type(exc).__name__}; no media details were logged.",xbmc.LOGWARNING)
    finally:
        # If Kodi is shutting down, its main loop may no longer service
        # synchronous GUI messages. Kodi owns and destroys these windows.
        # An ordinary add-on disable is detected separately by should_stop.
        gui_running=not mon.abortRequested()
        try:
            if current:
                current.close(detach_control=gui_running)
                if keeper and gui_running:keeper.forget(shown[0][0])
            if gui_running:
                detach(badge_window,badge)
                if keeper and badge_id:keeper.forget(badge_id[0])
        finally:
            if keeper:keeper.close()
            if gui_running:owner.clearProperty(FLAG)
