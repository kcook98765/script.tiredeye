"""Native tests for the exact installable TiredEye ZIP in an offline Kodi UI."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from zipfile import ZipFile

ROOT = Path("/scratch")
KODI = ROOT / "profile/.kodi"
VERSION = os.environ["VERSION"]
PACKAGE = Path(f"/packages/script.tiredeye-{VERSION}.zip")
LOCAL7_VERSION = "0.1.6~local7"
LOCAL7 = Path(f"/packages/script.tiredeye-{LOCAL7_VERSION}.zip")
ADDON = "script.tiredeye"
PROFILE = KODI / "userdata/addon_data" / ADDON
RECORDS = ("positions-by-window.json", "positions.json")
PROBE = ROOT / "settings-probe.json"
PHASE = os.environ["PHASE"]
LANE = os.environ["LANE"]
LENS_PROPERTY = "Window(Home).Property(local.tiredeye.active)"
MOVE = "Move TiredEye here"
TOGGLE = "Toggle TiredEye"
CONTEXT_WINDOW = 10106
FIRST_CONTEXT_BUTTON = 1001
MAX_CONTEXT_BUTTONS = 64
CURRENT_CONTROL = "System.CurrentControl"
CURRENT_CONTROL_ID = "System.CurrentControlId"
GENERAL_TAB = "General"
POSITION_TAB = "Overlay position"
PRESET_SETTING = "Position preset"
PRESET_LABELS = ("Default (by view)", "Top left", "Top right", "Bottom left", "Bottom right",
                 "Top center", "Left center", "Right center", "Bottom center")
IDLE_ICON_SETTING = "Show small icon when the card is closed"
BADGE_COLOR = bytes.fromhex("b7a6ff")


def rpc(method, **params):
    raw = subprocess.check_output(
        ["python3", "/harness/send-rpc.py", method, json.dumps(params)], timeout=8
    )
    result = json.loads(raw)
    if isinstance(result, dict) and "error" in result:
        raise AssertionError((method, result))
    return result


def key(*keys):
    subprocess.check_call(["python3", "/harness/key.py", *keys], timeout=12)


def gui():
    return rpc("GUI.GetProperties", properties=["currentwindow", "currentcontrol"])


def window():
    return gui()["currentwindow"]["id"]


def focused():
    return gui()["currentcontrol"].get("label", "")


def wait(predicate, purpose, timeout=15):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        value = predicate()
        if value:
            return value
        time.sleep(.16)
    raise AssertionError((purpose, gui()))


def find(text, direction="Down"):
    for _ in range(30):
        if text.casefold() in focused().casefold():
            return
        key(direction)
    raise AssertionError(("Could not focus " + text, gui()))


def condition(label):
    return rpc("XBMC.GetInfoBooleans", booleans=[label])[label]


def info(*labels):
    return rpc("XBMC.GetInfoLabels", labels=labels)


def active():
    return info(LENS_PROPERTY).get(LENS_PROPERTY) == "1"


def frames():
    return sorted((KODI / "temp").glob("focus-plot-*/*.png"))


def yes():
    for direction in ("Left", "Right", "Up", "Down"):
        if focused().strip().casefold() == "yes":
            break
        key(direction)
    assert focused().strip().casefold() == "yes", gui()
    key("Return")


def details():
    raw = subprocess.check_output([
        "python3", "/harness/send-rpc.py", "Addons.GetAddonDetails",
        json.dumps(dict(addonid=ADDON, properties=["version", "enabled"])),
    ], timeout=8)
    return json.loads(raw).get("addon", {})


def install(archive, version):
    assert rpc("GUI.ActivateWindow", window="addonbrowser") == "OK"
    wait(lambda: window() == 10040, "Add-on browser")
    find("Install from zip file")
    key("Return")
    if window() == 10100:
        yes()
    wait(lambda: window() == 10126, "ZIP picker")
    find("TiredEye offline ZIPs")
    key("Return")
    find(archive.name)
    key("Return")
    if window() == 10100:
        yes()
    wait(lambda: details().get("version") == version and details().get("enabled"),
         f"native install {version}", 30)
    addons = KODI / "addons"
    with ZipFile(archive) as package:
        installed = {path.relative_to(addons).as_posix() for path in (addons / ADDON).rglob("*")
                     if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}
        assert installed == set(package.namelist()), installed ^ set(package.namelist())
        for name in installed:
            assert (addons / name).read_bytes() == package.read(name), name
    print(f"PASS native ZIP installation {version} {hashlib.sha256(archive.read_bytes()).hexdigest()}")


def settings_probe(action="F5"):
    PROBE.unlink(missing_ok=True)
    key(action)
    wait(PROBE.is_file, "Kodi settings probe")
    return json.loads(PROBE.read_text())


def movie_list():
    route = "videodb://movies/titles/"

    def enter(parameters):
        assert rpc("GUI.ActivateWindow", window="home") == "OK"
        wait(lambda: window() == 10000, "native Home before re-entering Movies")
        assert rpc("GUI.ActivateWindow", window="videos", parameters=parameters) == "OK"

    def exact_route():
        return (window() == 10025 and
                info("Container.FolderPath").get("Container.FolderPath", "").rstrip("/") == route.rstrip("/"))

    # Retain Kodi's return flag on the regular route. Some builds can restore
    # a stale Videos directory with that flag after another library view.
    enter([route, "return"])
    try:
        wait(exact_route, "exact native Movies title route with return", timeout=3)
    except AssertionError:
        print("Movies return route restored a different directory, retrying from Home")
        enter([route])
        wait(exact_route, "exact native Movies title route after reset")
    if focused() in ("..", "[..]"):
        key("Down")
    wait(lambda: focused() in ("A Map of Stars", "Harbor Lights", "The Last Tram", "Winter Orchard"),
         "a synthetic movie focused")
    return focus_signature()


def focus_signature():
    state = info("ListItem.Label", "ListItem.DBID", "Container.CurrentItem", "Container.FolderPath")
    return window(), focused(), state


def context_focus():
    state = info(CURRENT_CONTROL_ID, CURRENT_CONTROL)
    return int(state.get(CURRENT_CONTROL_ID) or 0), state.get(CURRENT_CONTROL, "").strip()


def walk_context():
    def first_button():
        row = context_focus()
        return row if row[0] == FIRST_CONTEXT_BUTTON and row[1] else None

    first, label = wait(first_button, "first native Context button")
    rows = [(first, label)]
    for _ in range(MAX_CONTEXT_BUTTONS):
        key("Down")
        current, label = context_focus()
        if current == rows[-1][0]:
            # Give a delayed input event one more frame window before accepting
            # a menu that stops at the last row.
            time.sleep(.25)
            current, label = context_focus()
        if current in (first, rows[-1][0]):
            assert window() == CONTEXT_WINDOW, gui()
            return rows, current
        assert current == rows[-1][0] + 1 and label, (rows, current, label, gui())
        rows.append((current, label))
    raise AssertionError(("Context focus traversal exceeded its bound", rows))


def context_inventory():
    before = focus_signature()
    key("c")
    wait(lambda: window() == CONTEXT_WINDOW, "Kodi native Context dialog")
    rows, current = walk_context()
    return {"before": before, "walk": rows}, current


def expected_context(inventory):
    labels = [label for _, label in inventory["walk"]]
    return labels.count(TOGGLE) == 1 and MOVE not in labels


def context(stage, *, toggle=False):
    inventory, current = context_inventory()
    (ROOT / f"context-{stage}.json").write_text(json.dumps(inventory, indent=2) + "\n")
    assert expected_context(inventory), inventory
    if toggle:
        target, = [control for control, label in inventory["walk"] if label == TOGGLE]
        for _ in range(abs(target - current)):
            key("Down" if target > current else "Up")
        assert context_focus() == (target, TOGGLE), gui()
        key("Return")
    else:
        key("Escape")
    wait(lambda: window() != CONTEXT_WINDOW, "Context closed")


def open_settings(category):
    key("F7")
    wait(lambda: window() == 10140, "native add-on settings")
    key("Left")
    find(category)
    assert focused() == category, gui()
    key("Right")
    first = "Enable TiredEye" if category == GENERAL_TAB else PRESET_SETTING
    wait(lambda: focused().startswith(first), f"keyboard focus in {category} tab")


def select_spinner(label, option, choices):
    find(label)
    expected = f"{label} ({option})"
    for _ in range(choices):
        if focused() == expected:
            return
        key("Return")
    assert focused() == expected, gui()


def save_settings(start):
    key("F4")
    wait(lambda: focused().strip().casefold() == "ok", "settings OK")
    key("Return")
    wait(lambda: window() == start, "settings saved")


def configure_idle_icon(show):
    before = settings_probe()
    start = window()
    open_settings(GENERAL_TAB)
    find(IDLE_ICON_SETTING)
    if before["show_magnifier_icon"] != show:
        key("Return")
    save_settings(start)
    after = settings_probe()
    assert after == dict(before, show_magnifier_icon=show), after
    return after


def configure_reading_timers():
    before = settings_probe()
    assert before["settle_before_reading"] is True, before
    assert before["finish_scroll_before_minimize"] is False, before
    start = window()
    open_settings(category=GENERAL_TAB)
    select_spinner("Expand after inactivity", "5 seconds", 5)
    select_spinner("Auto-minimize after reading", "5 seconds", 7)
    save_settings(start)
    after = settings_probe()
    assert after == dict(before, settle_delay=4, display_timeout=1), after
    print("PASS General saves a five-second settle delay and a five-second reading timeout", after)


def assert_user_keymaps():
    maps = KODI / "userdata/keymaps"
    assert {entry.name for entry in maps.iterdir()} == {"tiredeye-fixture.xml", "tiredeye.xml"}
    assert (maps / "tiredeye.xml").read_bytes() == Path("/fixture/readme-keymap.xml").read_bytes()
    assert (maps / "tiredeye-fixture.xml").read_bytes() == Path("/fixture/keymap.xml").read_bytes()


def toggle_with_readme_key(card):
    before = focus_signature()
    assert settings_probe()["lens_enabled"] is True
    key("F12")
    wait(lambda: not active() and not frames(), "README F12 hides the card")
    assert settings_probe()["lens_enabled"] is False and details()["enabled"]
    assert focus_signature() == before
    key("F12")
    near_position(visible_card(f"{PHASE}-F12-on"), card)
    assert settings_probe()["lens_enabled"] is True and focus_signature() == before
    assert_user_keymaps()
    print("PASS README F12 keyboard toggle off and on, same item and card, keymaps unchanged")


def save_evidence(name, color=bytes.fromhex("ffe259")):
    file = ROOT / (name + ".ppm")
    raw = subprocess.check_output(["python3", "/harness/screenshot.py"], timeout=15)
    file.write_bytes(raw)
    header, dimensions, depth, pixels = raw.split(b"\n", 3)
    assert (header, depth) == (b"P6", b"255")
    width, height = map(int, dimensions.split())
    assert len(pixels) == width * height * 3
    points = []
    index = pixels.find(color)
    while index != -1:
        if index % 3 == 0:
            at = index // 3
            points.append((at % width, at // width))
        index = pixels.find(color, index + 3)
    box = None if not points else tuple(fn(p[i] for p in points) for fn in (min, max) for i in (0, 1))
    print(name, color.hex(), len(points), "bbox", box, "sha256", hashlib.sha256(raw).hexdigest())
    return len(points), box


def visible_card(name):
    wait(lambda: active() and frames(), f"expanded card for {name}")
    time.sleep(1.5)  # Allow animation and texture upload to settle on slower builds.
    count, box = save_evidence(name)
    assert count > 250, (name, count)
    return box


def near_position(actual, expected, tolerance=3):
    assert all(abs(a - b) <= tolerance for a, b in zip(actual[:2], expected[:2])), (actual, expected)


def visible_badge(name):
    def capture():
        if not frames():
            count, box = save_evidence(name, color=BADGE_COLOR)
            if count > 100:
                return box
        return None

    return wait(capture, name, timeout=4)


def assert_hidden_badge(name):
    assert not frames(), name
    assert save_evidence(name, color=BADGE_COLOR)[0] == 0, name
    assert not frames(), name


def timed_out_card(name, *, show_icon=True):
    # Call only after capturing an expanded card. A key, even F5, would make
    # the settling badge indistinguishable from a genuine reading timeout.
    before = focus_signature()
    wait(lambda: not frames(), f"{name}: expanded card closes without input", timeout=12)
    assert active() and focus_signature() == before, gui()
    if show_icon:
        return visible_badge(name)
    assert_hidden_badge(name)


def first_down():
    find("A Map of Stars")
    before = focus_signature()
    key("Down")

    def destination():
        current = focus_signature()
        return current if current != before else None

    return wait(destination, "first Down moves focus")


def assert_preset(box, preset, *, badge=False):
    left, top, right, bottom = box
    assert 25 <= left < right <= 1255 and 26 <= top < bottom <= 693, (preset, box)
    if preset == 0:
        near_position(box, (1212, 29) if badge else (845, 88))
        return
    edges = {
        1: ((left, 28), (top, 29)),
        2: ((right, 1251), (top, 29)),
        3: ((left, 28), (bottom, 690)),
        4: ((right, 1251), (bottom, 690)),
        5: ((top, 29), ((left + right) / 2, 640)),
        6: ((left, 28), ((top + bottom) / 2, 360)),
        7: ((right, 1251), ((top + bottom) / 2, 360)),
        8: ((bottom, 690), ((left + right) / 2, 640)),
    }
    assert all(abs(actual - expected) <= 3 for actual, expected in edges[preset]), (preset, box)


def assert_legacy_shortcut_inert():
    before = focus_signature()
    enabled = settings_probe()["lens_enabled"]
    key("F6")
    deadline = time.monotonic() + 1.4
    while time.monotonic() < deadline:
        assert focus_signature() == before and active() == enabled, gui()
        assert not condition("Window.IsVisible(TiredEyePosition.xml)"), gui()
        assert not list((KODI / "temp").glob("tiredeye-preview-*"))
        time.sleep(.12)
    assert settings_probe()["lens_enabled"] == enabled
    print(f"PASS obsolete direct move shortcut keeps native focus and toggle state ({enabled=})")


def toggle_with_context(stage):
    before = focus_signature()
    assert active()
    context(stage + "-off", toggle=True)
    wait(lambda: not active() and not frames(), "Context Toggle clears reading card")
    assert focus_signature() == before and not settings_probe()["lens_enabled"], gui()
    context(stage + "-on", toggle=True)
    wait(active, "Context Toggle resumes reading")
    assert focus_signature() == before and settings_probe()["lens_enabled"], gui()
    print("PASS native Context has one Toggle, retains focus and has no Move entry")


def check_lifecycle():
    assert rpc("Addons.SetAddonEnabled", addonid=ADDON, enabled=False) == "OK"
    wait(lambda: not active() and not frames() and not details().get("enabled"), "disable cleanup", 18)
    assert rpc("JSONRPC.Ping") == "pong"
    count, _ = save_evidence("disabled")
    assert count < 250, count
    assert rpc("Addons.SetAddonEnabled", addonid=ADDON, enabled=True) == "OK"
    wait(lambda: details().get("enabled") and active() and frames(), "renderer returns after enable", 18)
    print("PASS active renderer disable, cleanup and re-enable")


def presets(stock_down=None):
    movie_list()
    if stock_down is None:
        saved = settings_probe()
        assert saved["overlay_corner"] == 8 and saved["show_magnifier_icon"] is False, saved
        assert saved["text_size"] == 3 and saved["display_timeout"] == 1 and saved["settle_delay"] == 4, saved
        assert_preset(visible_card("presets-cold-bottom"), 8)
        context("presets-cold")
    else:
        defaults = settings_probe()
        assert defaults["overlay_corner"] == 0 and defaults["show_magnifier_icon"] is True, defaults
        assert defaults["display_timeout"] == 0 and defaults["lens_enabled"] is True, defaults
        assert_preset(visible_card("preset-0-default"), 0)
        configure_reading_timers()
        for preset in range(1, 9):
            if preset == 8:
                open_settings(GENERAL_TAB)
                select_spinner("Lens text size", "175%", 4)
                save_settings(10025)
                assert settings_probe()["text_size"] == 3
            open_settings(POSITION_TAB)
            select_spinner(PRESET_SETTING, PRESET_LABELS[preset], len(PRESET_LABELS))
            save_settings(10025)
            assert_preset(visible_badge(f"preset-{preset}-waiting"), preset, badge=True)
            assert_preset(visible_card(f"preset-{preset}-expanded"), preset)
            assert_preset(timed_out_card(f"preset-{preset}-minimized"), preset, badge=True)
            assert settings_probe()["overlay_corner"] == preset
            configure_idle_icon(False)
            wait(lambda: not frames(), "settling with the idle icon off")
            assert_hidden_badge(f"preset-{preset}-hidden-waiting")
            assert_preset(visible_card(f"preset-{preset}-expanded-icon-off"), preset)
            timed_out_card(f"preset-{preset}-hidden-minimized", show_icon=False)
            if preset < 8:
                configure_idle_icon(True)

        find("A Map of Stars")
        visible_card("before-single-down")
        assert first_down() == stock_down, (focus_signature(), stock_down)
        print("PASS one Down from an expanded card matches the stock Movies destination")
        toggle_with_context("presets")
        assert_legacy_shortcut_inert()
        toggle_with_readme_key(visible_card("bottom-center-with-icon-off"))
        check_lifecycle()
        print("PASS eight presets, waiting and timeout, and expanded card with the idle icon off")
    assert all(not (PROFILE / name).exists() for name in RECORDS)
    assert_user_keymaps()


def write_legacy_records():
    payloads = (
        {"version": 1, "default": [.30, .38], "windows": {"skin.estuary": {"10025": [.53, .61]}}},
        {"version": 1, "default": [.29, .44], "windows": {"skin.estuary": {"10025.movies": [.4, .7]}}},
    )
    for name, payload in zip(RECORDS, payloads):
        data = (json.dumps(payload, indent=2) + "\n").encode()
        (PROFILE / name).write_bytes(data)
        (ROOT / f"local7-{name}").write_bytes(data)


def upgrade(*, cold):
    before_file = ROOT / "local7-settings.json"
    preset = 3 if PHASE == "upgrade-shared" else 7
    if not cold:
        install(LOCAL7, LOCAL7_VERSION)
        movie_list()
        old = settings_probe("F10")
        mode = 1 if PHASE == "upgrade-shared" else 2
        assert old["placement_mode"] == mode and old["overlay_corner"] == preset, old
        assert old["show_magnifier_icon"] is False and old["lens_enabled"] is False, old
        write_legacy_records()
        wait(lambda: not active() and not frames(), "Local7 saved lens off")
        key("F12")
        custom = visible_card("local7-placement-before-upgrade")
        assert 100 < custom[0] < 600 and 80 < custom[1] < 500, custom
        key("F12")
        wait(lambda: not active() and not frames(), "Local7 lens off before upgrade")
        assert settings_probe() == old
        before_file.write_text(json.dumps(old, indent=2) + "\n")
        install(PACKAGE, VERSION)

    movie_list()
    before = json.loads(before_file.read_text())
    del before["placement_mode"]
    after = settings_probe()
    assert after == before, (before, after)
    stage = "restart" if cold else "upgrade"
    (ROOT / f"local8-settings-{stage}.json").write_text(json.dumps(after, indent=2) + "\n")
    wait(lambda: not active() and not frames(), "lens preference remains off")
    assert_legacy_shortcut_inert()
    context(stage + "-lens-off", toggle=True)
    assert_preset(visible_card(stage + "-saved-preset-icon-off"), preset)
    toggle_with_readme_key(visible_card(stage + "-before-f12"))
    key("F12")
    wait(lambda: not active() and not frames(), "restore saved lens-off state")
    assert settings_probe() == after
    for name in RECORDS:
        assert (PROFILE / name).read_bytes() == (ROOT / f"local7-{name}").read_bytes(), name
    print(f"PASS {PHASE} {stage} keeps settings and position record bytes and renders saved preset {preset}")


def main():
    version = rpc("Application.GetProperties", properties=["version"])["version"]
    print("Native Kodi", version)
    assert (version["major"], version["minor"]) == {
        "matrix": (19, 5), "nexus": (20, 5), "omega": (21, 3), "piers": (22, 0)
    }[LANE], version
    if LANE == "piers":
        assert version["tag"] == "releasecandidate" and str(version["tagversion"]) == "2"
    pil = rpc("Addons.GetAddonDetails", addonid="script.module.pil", properties=["version", "enabled"])
    print("Imaging dependency", pil)
    assert pil["addon"]["enabled"], pil

    cold = os.environ.get("COLD_START") == "1"
    if cold:
        assert details().get("version") == VERSION and details().get("enabled")
    else:
        for _ in range(50):
            if window() != 10100:
                break
            if focused().strip().casefold() != "no":
                key("Left")
            assert focused().strip().casefold() == "no", gui()
            key("Return")
        assert not details()
    if PHASE == "presets":
        stock_down = None
        if not cold:
            movie_list()
            stock_down = first_down()
            install(PACKAGE, VERSION)
        presets(stock_down)
    else:
        upgrade(cold=cold)

    log = (KODI / "temp/kodi.log").read_text(errors="replace")
    for failure in ("Error Contents: module 'sqlite3' has no attribute 'SQLITE_BUSY'",
                    "TiredEye paused after ", "TiredEye position editor stopped ("):
        assert failure not in log, failure
    try:
        assert rpc("Application.Quit") == "OK"
    except (json.JSONDecodeError, ConnectionResetError):
        print("Quit acknowledgement closed; container checks process exit")


if __name__ == "__main__":
    main()
