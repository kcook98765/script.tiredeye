"""Read settings, or seed an upgrade from the exact Local7 fixture."""
import json
import os
from pathlib import Path
import sys

import xbmcaddon

addon = xbmcaddon.Addon("script.tiredeye")
version = addon.getAddonInfo("version")
ints = ("overlay_corner", "text_size", "post_scroll_hold", "list_speed", "info_speed",
        "settle_delay", "display_timeout")
bools = ("lens_enabled", "show_magnifier_icon", "settle_before_reading",
         "finish_scroll_before_minimize", "verbose")
if sys.argv[1:] == ["seed-local7"]:
    mode, preset = {"upgrade-shared": (1, 3), "upgrade-window": (2, 7)}[os.environ["PHASE"]]
    if version != "0.1.6~local7":
        raise RuntimeError("The legacy seed requires Local7")
    # Kodi's embedded Python can compile out assert statements.
    for name, value in (
        ("overlay_corner", preset), ("placement_mode", mode), ("text_size", 3),
        ("settle_delay", 4), ("list_speed", 1), ("post_scroll_hold", 6),
    ):
        if not addon.setSettingInt(name, value):
            raise RuntimeError(f"Could not set {name}")
    for name, value in (
        ("show_magnifier_icon", False), ("lens_enabled", False),
        ("finish_scroll_before_minimize", True),
    ):
        if not addon.setSettingBool(name, value):
            raise RuntimeError(f"Could not set {name}")
elif sys.argv[1:] != ["read"]:
    raise ValueError("Unknown fixture command")

state = {name: addon.getSettingInt(name) for name in ints}
state.update({name: addon.getSettingBool(name) for name in bools})
if version == "0.1.6~local7":
    state["placement_mode"] = addon.getSettingInt("placement_mode")
out = Path("/scratch/settings-probe.json")
temp = out.with_suffix(".tmp")
temp.write_text(json.dumps(state))
temp.replace(out)
