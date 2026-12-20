from enum import Enum
from time import sleep

import xbmcaddon

ADDON_ID='script.tiredeye'
SCROLL={0:('Off',0),1:('Slow',2800),2:('Normal',1850),3:('Fast',1050)}
# Append new presets so saved enum indices keep their meaning.
SIZES=(100,125,150,175,90,75)
TIMEOUTS=(0,5,10,15,20,25,30)
ADDON=xbmcaddon.Addon(ADDON_ID)


class DisplayMode(str, Enum):
    OVERLAY = "overlay"


def _read_setting(getter, key):
    try:
        return getter(key)
    except TypeError as exc:
        if exc.args != ("Invalid setting type",):
            raise
    # Saving settings can clear the running add-on's definitions during a
    # Kodi reload. Give it one chance to finish before surfacing the error.
    sleep(.05)
    return getter(key)


def read_bool(key):
    return _read_setting(ADDON.getSettingBool, key)


def read_int(key):
    return _read_setting(ADDON.getSettingInt, key)


def size():
    selection=read_int('text_size')
    return SIZES[selection] if 0<=selection<len(SIZES) else SIZES[0]


def display_mode():
    try:
        return DisplayMode(_read_setting(ADDON.getSettingString, "display_mode"))
    except ValueError:
        return DisplayMode.OVERLAY
    except TypeError as exc:
        if exc.args != ("Invalid setting type",):
            raise
        return DisplayMode.OVERLAY
