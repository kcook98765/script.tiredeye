"""Route explicit script and native context actions."""
import xbmcgui

from .settings import ADDON, read_bool


def dispatch(args):
    if args != ["toggle"]:
        return
    enabled = not read_bool("lens_enabled")
    saved = ADDON.setSettingBool("lens_enabled", enabled)
    string_id = (32044 if enabled else 32045) if saved else 32046
    xbmcgui.Dialog().notification("TiredEye", ADDON.getLocalizedString(string_id), time=2200)
