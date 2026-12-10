import xbmc
try:
    from resources.lib.runtime import run
except ImportError:
    xbmc.log('TiredEye could not load its Kodi image library.',xbmc.LOGERROR)
else:
    run()
