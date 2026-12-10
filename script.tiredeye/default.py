import xbmcaddon
import xbmcgui

addon=xbmcaddon.Addon()
enabled=not addon.getSettingBool('lens_enabled')
addon.setSettingBool('lens_enabled',enabled)
xbmcgui.Dialog().notification('TiredEye','Lens on' if enabled else 'Lens off',time=1600)
