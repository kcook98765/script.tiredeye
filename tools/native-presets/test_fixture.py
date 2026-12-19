"""Offline checks for the native Kodi Lab fixture logic."""
import json
import os
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]


class FixtureTests(TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"VERSION": "0.1.6~local8", "PHASE": "presets", "LANE": "piers"}):
            self.fixture = runpy.run_path(str(HERE / "fixture/check.py"))
        self.state = self.fixture["context_inventory"].__globals__

    def context_rows(self, labels, *, wrap):
        position = 0

        def key(name):
            nonlocal position
            if name == "Down":
                position = ((position + 1) % len(labels) if wrap
                            else min(position + 1, len(labels) - 1))
            else:
                self.assertEqual(name, "c")

        def info(*names):
            return dict(zip(names, (str(1001 + position), labels[position])))

        with patch.dict(self.state, {"key": key, "info": info, "window": lambda: 10106,
                                     "focus_signature": Mock()}), patch("time.sleep"):
            inventory, _ = self.fixture["context_inventory"]()
        return inventory

    def test_walk_finds_toggle_and_rejects_obsolete_move_below_the_fold(self):
        labels = ["Play"] * 8 + ["Toggle TiredEye"]
        inventory = self.context_rows(labels, wrap=True)
        self.assertEqual([label for _, label in inventory["walk"]], labels)
        self.assertTrue(self.fixture["expected_context"](inventory))
        labels.append("Move TiredEye here")
        self.assertFalse(self.fixture["expected_context"](self.context_rows(labels, wrap=True)))

    def test_walk_ends_at_last_row_and_requires_one_toggle(self):
        for labels in (["Play", "Information"], ["Play", "Toggle TiredEye", "Toggle TiredEye"]):
            inventory = self.context_rows(labels, wrap=False)
            self.assertEqual([label for _, label in inventory["walk"]], labels)
            self.assertFalse(self.fixture["expected_context"](inventory))

    def test_movie_route_preserves_return_and_retries_a_stale_videos_path(self):
        route = "videodb://movies/titles/"
        for initially_stale in (False, True):
            with self.subTest(initially_stale=initially_stale):
                window = 10025
                folder = "videodb://tvshows/titles/"

                def activate(method, **args):
                    nonlocal window, folder
                    self.assertEqual(method, "GUI.ActivateWindow")
                    if args["window"] == "home":
                        window = 10000
                    else:
                        window = 10025
                        if not initially_stale or args["parameters"] == [route]:
                            folder = route
                    return "OK"

                def wait(predicate, _, timeout=15):
                    if not predicate():
                        raise AssertionError()

                rpc = Mock(side_effect=activate)
                keys = Mock()
                with patch.dict(self.state, {
                    "rpc": rpc, "key": keys, "window": lambda: window, "wait": wait,
                    "info": lambda *labels: {label: folder for label in labels if label == "Container.FolderPath"},
                    "focused": lambda: "A Map of Stars",
                }):
                    self.fixture["movie_list"]()
                routes = [call.kwargs["parameters"] for call in rpc.call_args_list if "parameters" in call.kwargs]
                self.assertEqual(routes, [[route, "return"], [route]] if initially_stale else [[route, "return"]])
                keys.assert_not_called()

    def test_first_down_sends_exactly_one_key_and_reads_the_destination(self):
        signatures = Mock(side_effect=[("Movies", "A Map of Stars"), ("Movies", "Harbor Lights")])
        key = Mock()
        with patch.dict(self.state, {"key": key, "find": Mock(), "focus_signature": signatures}):
            self.assertEqual(self.fixture["first_down"](), ("Movies", "Harbor Lights"))
        key.assert_called_once_with("Down")

    def test_fixture_loads_the_exact_readme_keymap_without_overriding_it(self):
        readme = (SOURCE / "README.md").read_text()
        documented, = re.findall(r"```xml\n(<keymap>.*?</keymap>\n)```", readme, re.S)
        self.assertEqual((HERE / "fixture/readme-keymap.xml").read_text(), documented)
        keymap = ET.fromstring(documented)
        self.assertEqual(keymap.findtext("global/keyboard/f12"), "RunScript(script.tiredeye,toggle)")
        fixture_map = ET.parse(HERE / "fixture/keymap.xml")
        self.assertIsNone(fixture_map.find(".//f12"))
        self.assertEqual(fixture_map.findtext("global/keyboard/f6"), "RunScript(script.tiredeye,position)")

    def test_optimized_probe_seeds_local7_and_reads_common_settings_in_local8(self):
        probe = HERE / "fixture/setting_probe.py"
        code = compile(probe.read_text(), str(probe), "exec", optimize=1)
        for phase, mode, preset in (("upgrade-shared", 1, 3), ("upgrade-window", 2, 7)):
            with self.subTest(phase=phase), TemporaryDirectory() as root:
                values = {}

                def set_value(name, value):
                    values[name] = value
                    return True

                addon = Mock(getAddonInfo=Mock(return_value="0.1.6~local7"),
                             setSettingBool=set_value, setSettingInt=set_value,
                             getSettingBool=lambda key: values.get(key, False),
                             getSettingInt=lambda key: values.get(key, 0))
                result = Path(root) / "probe.json"
                with patch("pathlib.Path", return_value=result), patch.dict(
                    sys.modules, {"xbmcaddon": Mock(Addon=Mock(return_value=addon))}
                ), patch.dict(os.environ, {"PHASE": phase}), patch.object(sys, "argv", [str(probe), "seed-local7"]):
                    exec(code, {})
                    before = json.loads(result.read_text())
                    self.assertEqual((before.pop("placement_mode"), before["overlay_corner"]), (mode, preset))
                    self.assertIs(before["show_magnifier_icon"], False)
                    self.assertIs(before["lens_enabled"], False)
                    addon.getAddonInfo.return_value = "0.1.6~local8"
                    sys.argv[-1] = "read"
                    exec(code, {})
                    self.assertEqual(json.loads(result.read_text()), before)
                    self.assertEqual(values["placement_mode"], mode)

    def test_native_geometry_assertions_distinguish_corner_and_center_bounds(self):
        check = self.fixture["assert_preset"]
        check((28, 364, 434, 690), 3)
        check((437, 364, 842, 690), 8)
        check((1209, 339, 1251, 380), 7, badge=True)
        with self.assertRaises(AssertionError):
            check((845, 88, 1251, 414), 8)

    def test_record_fixture_has_valid_json_for_both_legacy_formats(self):
        with TemporaryDirectory() as root:
            root = Path(root)
            profile = root / "profile"
            profile.mkdir()
            with patch.dict(self.state, {"ROOT": root, "PROFILE": profile}):
                self.fixture["write_legacy_records"]()
            for name in self.state["RECORDS"]:
                record = profile / name
                self.assertEqual(record.read_bytes(), (root / f"local7-{name}").read_bytes())
                self.assertEqual(json.loads(record.read_text())["version"], 1)


if __name__ == "__main__":
    main()
