import importlib
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

try:
    import PIL
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

ADDON = Path(__file__).resolve().parents[1] / "script.tiredeye"
sys.path.insert(0, str(ADDON))

from resources.lib.placement import EDGE_CENTERS


class ListControl:
    def getId(self):
        return 50


class ControlsTests(TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.profile = Path(work.name)
        self.preferences = {"lens_enabled": False, "show_magnifier_icon": False}
        addon = SimpleNamespace(getSettingBool=self.preferences.get, setSettingBool=Mock(side_effect=self.set_bool),
                                getSettingInt=lambda key: self.preferences.get(key, 0),
                                getSettingString=lambda key: self.preferences.get(key, ""),
                                getAddonInfo=Mock(side_effect=AssertionError("unexpected profile lookup")),
                                getLocalizedString=str)
        self.notice = Mock()
        gui = SimpleNamespace(WindowXMLDialog=Mock(), ControlList=ListControl,
                              getCurrentWindowId=Mock(return_value=10025),
                              getCurrentWindowDialogId=Mock(return_value=9999),
                              getScreenWidth=lambda: 1280, getScreenHeight=lambda: 720,
                              Window=Mock(), Dialog=Mock(return_value=SimpleNamespace(notification=self.notice)))
        self.monitor = Mock()
        self.monitor.abortRequested.return_value = False
        self.monitor.waitForAbort.return_value = False
        self.labels = {"ListItem.Label": "A Map of Stars", "ListItem.FolderPath": "videodb://movies/titles/1",
                       "Container.FolderPath": "videodb://movies/titles/", "Container.CurrentItem": "2"}
        core = SimpleNamespace(getSkinDir=lambda: "skin.estuary", Monitor=lambda: self.monitor,
                               getInfoLabel=lambda key: self.labels.get(key, ""),
                               getCondVisibility=lambda _: False,
                               Player=lambda: SimpleNamespace(isPlayingVideo=lambda: False),
                               log=Mock(), LOGWARNING=2)
        mocks = patch.dict(sys.modules, {
            "xbmc": core, "xbmcgui": gui, "xbmcaddon": SimpleNamespace(Addon=lambda _: addon),
            "xbmcvfs": SimpleNamespace(translatePath=lambda _: work.name),
            "PIL": SimpleNamespace(Image=Mock(), ImageDraw=Mock(), ImageFont=Mock()),
        })
        mocks.start()
        self.addCleanup(mocks.stop)
        for name in ("controls", "overlay", "selection", "settings", "runtime", "nexus_overlay"):
            sys.modules.pop(f"resources.lib.{name}", None)
        self.gui = gui
        self.item = object()
        self.addon = addon
        self.core = core

    def set_bool(self, key, value):
        self.preferences[key] = value
        return True

    def invoke(self, script, *args, item=None):
        with patch.object(sys, "argv", [script, *args]):
            if item is None:
                runpy.run_path(str(ADDON / script), run_name="__main__")
            else:
                with patch.object(sys, "listitem", item, create=True):
                    runpy.run_path(str(ADDON / script), run_name="__main__")

    def test_program_and_manifest_context_entry_points_toggle(self):
        self.invoke("default.py")
        self.assertTrue(self.preferences["lens_enabled"])
        item, = ET.parse(ADDON / "addon.xml").findall(".//extension[@point='kodi.context.item']/menu/item")
        self.assertEqual(item.findtext("label"), "Toggle TiredEye")
        self.assertEqual(item.findtext("visible"), "!ListItem.IsParentFolder")
        self.assertEqual((item.get("library"), item.get("args")), ("context.py", "toggle"))
        self.invoke(item.get("library"), item.get("args"), item=self.item)
        self.assertFalse(self.preferences["lens_enabled"])
        self.assertIs(self.preferences["show_magnifier_icon"], False)

    def test_obsolete_commands_and_malformed_invocations_are_inert(self):
        self.preferences["placement_mode"] = 2
        commands = (("position",), ("position-default",), ("position-shared",), ("position-window",),
                    ("",), ("Toggle",), ("toggle", "position"), ("unknown",))
        for args in commands:
            with self.subTest(args=args):
                self.invoke("default.py", *args)
                self.invoke("context.py", *args, item=self.item)
        self.invoke("context.py", item=self.item)
        self.invoke("context.py", "toggle")
        self.assertFalse(self.preferences["lens_enabled"])
        self.addon.setSettingBool.assert_not_called()
        self.gui.Window.assert_not_called()
        self.gui.WindowXMLDialog.assert_not_called()
        self.gui.Dialog.assert_not_called()
        self.gui.getCurrentWindowId.assert_not_called()
        self.gui.getCurrentWindowDialogId.assert_not_called()
        self.addon.getAddonInfo.assert_not_called()

    def test_native_toggle_retries_the_read_and_writes_once(self):
        self.addon.getSettingBool = Mock(side_effect=[TypeError("Invalid setting type"), False])
        with patch("resources.lib.settings.sleep") as backoff:
            self.invoke("context.py", "toggle", item=self.item)
        backoff.assert_called_once()
        self.assertEqual(self.addon.getSettingBool.call_count, 2)
        self.addon.setSettingBool.assert_called_once_with("lens_enabled", True)
        self.assertTrue(self.preferences["lens_enabled"])
        self.assertIs(self.preferences["show_magnifier_icon"], False)
        self.core.log.assert_not_called()

    def test_readme_f12_uses_the_script_entry_point(self):
        readme = (ADDON.parent / "README.md").read_text()
        keymap = ET.fromstring(re.search(r"<keymap>.*?</keymap>", readme, re.S).group())
        command = keymap.findtext("global/keyboard/f12")
        addon_id, argument = re.fullmatch(r"RunScript\(([^,]+),([^,]+)\)", command).groups()
        self.assertEqual((addon_id, argument), (ADDON.name, "toggle"))
        for expected in (True, False):
            self.invoke("default.py", argument)
            self.assertIs(self.preferences["lens_enabled"], expected)
            self.assertIs(self.preferences["show_magnifier_icon"], False)
        self.gui.Window.assert_not_called()

    def test_settings_keep_exact_preset_ids_and_defaults(self):
        settings = ET.parse(ADDON / "resources/settings.xml")
        position = settings.find(".//category[@label='32065']")
        preset, = position.findall("setting")
        self.assertEqual(preset.attrib, {
            "id": "overlay_corner", "label": "32026", "type": "enum", "default": "0",
            "lvalues": "32027|32028|32029|32030|32031|32071|32072|32073|32074",
        })
        self.assertIsNone(settings.find(".//setting[@id='placement_mode']"))
        self.assertIsNone(settings.find(".//setting[@type='action']"))
        for key in ("show_magnifier_icon", "lens_enabled"):
            setting = settings.find(f".//setting[@id='{key}']")
            self.assertEqual((setting.get("type"), setting.get("default")), ("bool", "true"))

    def test_reading_size_keeps_existing_enum_indices_and_default(self):
        settings = importlib.import_module("resources.lib.settings")
        xml = ET.parse(ADDON / "resources/settings.xml").find(".//setting[@id='text_size']")
        self.assertEqual(xml.get("default"), "0")
        self.assertEqual(xml.get("lvalues").split("|"), [str(i) for i in
                         (32009, 32010, 32011, 32012, 32078, 32079)])
        for index, percent in enumerate((100, 125, 150, 175, 90, 75)):
            self.preferences["text_size"] = index
            self.assertEqual(settings.size(), percent)
        for index in (-1, 6, 99):
            self.preferences["text_size"] = index
            self.assertEqual(settings.size(), 100)

    def test_compact_focus_modes_and_menu_fallback(self):
        selection = importlib.import_module("resources.lib.selection")
        self.preferences["text_size"] = 5
        window = self.gui.Window.return_value
        window.getFocus.side_effect = ListControl
        self.labels.update({"ListItem.DBType": "movie", "ListItem.Year": "2032"})
        self.assertEqual(selection.focus()[2:4], ("title", "A Map of Stars"))
        self.labels["ListItem.Plot"] = "A generated plot with enough words to wrap."
        self.assertEqual(selection.focus()[2:], (
            "generic", "A Map of Stars", self.labels["ListItem.Plot"], ("Off", 0), 75, "2032"))
        window.getFocus.side_effect = None
        self.assertIsNone(selection.focus())
        self.gui.getCurrentWindowDialogId.return_value = 10106
        self.assertIsNone(selection.focus())
        self.gui.getCurrentWindowDialogId.return_value = 12003
        window.getFocusId.return_value = 138
        self.assertEqual(selection.focus()[2], "plot")
        window.getFocusId.return_value = 8
        for response, title in (('{"result":{"currentcontrol":{"label":"Cast ()"}}}', "Cast"),
                                ('{"result":{}}', "Movie Info")):
            self.core.executeJSONRPC = Mock(return_value=response)
            self.assertEqual(selection.focus()[2:], ("control", title, "", ("Off", 0), 75, ""))

    def test_compact_cards_scale_full_pillow_texture_at_each_anchor(self):
        if Image is None:
            self.skipTest("Requires the Pillow dependency bundled by Kodi")
        overlay = importlib.import_module("resources.lib.overlay")
        self.core.getSkinDir = lambda: "skin.other"
        self.gui.ControlImage = Mock()
        title = "Synthetic title with many words for testing the reading card"
        plot = " ".join(["Crème brûlée, an exceptionallylongunbrokenword" * 2] * 12)
        modes = ((10025, "title", (1268, 132, 610, 310)),
                 (10025, "generic", (1268, 132, 610, 490)),
                 (12003, "plot", (34, 165, 575, 505)),
                 (12003, "control", (1350, 36, 534, 151)))
        with patch.dict(sys.modules, PIL=PIL), patch.multiple(
            overlay, Image=Image, ImageDraw=ImageDraw, ImageFont=ImageFont
        ):
            for wid, mode, original in modes:
                x0, y0, bw, bh = original
                window = Mock()
                window.getWidth.return_value, window.getHeight.return_value = 1920, 1080
                state = (wid, 0, mode, title, plot, ("Fast", 1050), 100, "2032 · Demo" if mode != "control" else "")
                baseline = overlay.Panel(window, state, self.profile)
                self.addCleanup(baseline.close)
                expected_image = baseline.prev.read_bytes()
                for percent in (90, 75):
                    w, h = round(bw * percent / 100), round(bh * percent / 100)
                    reference = (
                        (x0 if mode == "plot" else x0 + bw - w, y0),
                        (42, 44), (1878 - w, 44), (42, 1036 - h), (1878 - w, 1036 - h),
                        (round((1920 - w) / 2), 44), (42, round((1080 - h) / 2)),
                        (1878 - w, round((1080 - h) / 2)), (round((1920 - w) / 2), 1036 - h),
                    )
                    for width, height in ((1280, 720), (1920, 1080), (3840, 2160)):
                        window.getWidth.return_value, window.getHeight.return_value = width, height
                        for anchor, (x, y) in enumerate(reference):
                            with self.subTest(mode=mode, percent=percent, display=(width, height), anchor=anchor):
                                panel = overlay.Panel(window, (*state[:6], percent, state[7]), self.profile, corner=anchor)
                                try:
                                    actual = self.gui.ControlImage.call_args.args[:4]
                                    expected = tuple(round(value * ratio) for value, ratio in
                                                     zip((x, y, w, h), (width/1920, height/1080)*2))
                                    # Center presets round their safe area directly in skin coordinates.
                                    for observed, target in zip(actual, expected):
                                        self.assertAlmostEqual(observed, target, delta=1 if anchor >= 5 else 0)
                                    self.assertEqual(panel.prev.read_bytes(), expected_image)
                                    self.assertEqual((panel.visible, panel.line, panel.maxoffset, panel.can_scroll),
                                                     (baseline.visible, baseline.line, baseline.maxoffset, baseline.can_scroll))
                                    if panel.can_scroll:
                                        now = panel.since + 2.5 + (panel.maxoffset + 1) * panel.ms / (panel.line * 1000)
                                        with patch.object(overlay.time, "monotonic", return_value=now):
                                            panel.tick(finish_scroll=True)
                                        self.assertEqual(panel.offset, panel.maxoffset)
                                        self.assertIsNotNone(panel.bottom_since)
                                        self.assertNotEqual(panel.prev.read_bytes(), expected_image)
                                finally:
                                    panel.close()

    def test_manual_placement_runtime_files_are_absent(self):
        for relative in ("resources/lib/position_dialog.py", "resources/lib/placement_store.py",
                         "resources/skins/Default/1080i/TiredEyePosition.xml"):
            self.assertFalse((ADDON / relative).exists(), relative)

    def test_display_mode_defaults_to_overlay_without_changing_saved_settings(self):
        settings = importlib.import_module("resources.lib.settings")
        self.assertIs(settings.display_mode(), settings.DisplayMode.OVERLAY)
        for saved in ("overlay", "0", "Overlay", "snapshot", "future-mode", None):
            with self.subTest(saved=saved):
                self.preferences["display_mode"] = saved
                self.assertIs(settings.display_mode(), settings.DisplayMode.OVERLAY)
                self.assertEqual(self.preferences["display_mode"], saved)
        self.addon.getSettingString = Mock(side_effect=TypeError("Invalid setting type"))
        with patch.object(settings, "sleep") as backoff:
            self.assertIs(settings.display_mode(), settings.DisplayMode.OVERLAY)
        backoff.assert_called_once()

    def test_renderer_survives_transient_typed_reads_and_draws_with_current_settings(self):
        runtime = importlib.import_module("resources.lib.runtime")
        self.preferences.update(lens_enabled=True, list_speed=3, text_size=4)
        recovering = {"overlay_corner", "lens_enabled", "list_speed", "text_size"}

        def read(key):
            if key in recovering:
                recovering.remove(key)
                raise TypeError("Invalid setting type")
            return self.preferences.get(key, 0)

        self.addon.getSettingBool = self.addon.getSettingInt = read
        home = Mock()
        home.getProperty.return_value = ""
        home.getFocus.side_effect = ListControl
        self.gui.Window = lambda _: home
        self.monitor.waitForAbort.side_effect = [False, False, False, True]
        panel = Mock()
        panel.return_value.auto_minimize_due.return_value = False
        clock = Mock(side_effect=[0, .1, .4, .6])
        with patch("resources.lib.settings.sleep", create=True) as backoff, patch.object(
            runtime, "Panel", panel
        ), patch.object(runtime, "time", SimpleNamespace(monotonic=clock)):
            runtime.run(lambda: False)
        self.core.log.assert_not_called()
        self.assertEqual(recovering, set())
        self.assertEqual(backoff.call_count, 4)
        panel.assert_called_once()
        self.assertEqual(panel.call_args.args[1][5:7], (("Fast", 1050), 90))
        panel.return_value.tick.assert_called_once()

    def test_renderer_reports_persistent_and_unrelated_read_errors_privately(self):
        runtime = importlib.import_module("resources.lib.runtime")
        home = Mock()
        self.gui.Window = lambda _: home
        for error, attempts in ((TypeError("Invalid setting type"), 2),
                                (TypeError("private detail"), 1),
                                (RuntimeError("private detail"), 1)):
            with self.subTest(error=error):
                self.core.log.reset_mock()
                self.addon.getSettingInt = Mock(side_effect=error)
                with patch("resources.lib.settings.sleep") as backoff:
                    runtime.run(lambda: False)
                self.assertEqual(self.addon.getSettingInt.call_count, attempts)
                self.assertEqual(backoff.call_count, attempts - 1)
                self.core.log.assert_called_once_with(
                    f"TiredEye paused after {type(error).__name__}; no media details were logged.",
                    self.core.LOGWARNING,
                )

    def test_badge_bounds_preserve_default_and_corner_insets(self):
        overlay = importlib.import_module("resources.lib.overlay")
        window = SimpleNamespace(getWidth=lambda: 1024, getHeight=lambda: 768)
        legacy = ((1818, 44, 64, 64), (42, 44, 64, 64), (1814, 44, 64, 64),
                  (42, 972, 64, 64), (1814, 972, 64, 64))
        for corner, expected in enumerate(legacy):
            self.assertEqual(overlay.badge_bounds(window, corner), expected)
        self.core.getSkinDir = lambda: "skin.other"
        for corner, expected in enumerate(legacy):
            self.assertEqual(overlay.badge_bounds(window, corner), overlay.bounds(window, expected))

    def test_center_presets_scale_with_skin_and_keep_their_edge_at_any_display_aspect(self):
        overlay = importlib.import_module("resources.lib.overlay")
        self.core.getSkinDir = lambda: "skin.other"
        for width, height in ((640, 480), (1024, 768), (1280, 720), (1920, 1080), (3440, 1440)):
            self.labels.update({"System.ScreenWidth": "3840", "System.ScreenHeight": "1080"})
            window = SimpleNamespace(getWidth=lambda: width, getHeight=lambda: height)
            insets = (-(-42 * width // 1920), -(-44 * height // 1080), 1878 * width // 1920,
                      1036 * height // 1080)
            for preset, anchor in EDGE_CENTERS.items():
                with self.subTest(resolution=(width, height), preset=preset):
                    card = (34, 165, 575, 505)
                    scaled = overlay.bounds(window, card, anchor=anchor)
                    badge = overlay.badge_bounds(window, preset)
                    for x, y, w, h in (scaled, badge):
                        left, top, right, bottom = insets
                        self.assertLessEqual(left, x)
                        self.assertLessEqual(top, y)
                        self.assertLessEqual(x + w, right)
                        self.assertLessEqual(y + h, bottom)
                        self.assertAlmostEqual(x + anchor[0] * w, left + anchor[0] * (right - left), delta=.5)
                        self.assertAlmostEqual(y + anchor[1] * h, top + anchor[1] * (bottom - top), delta=.5)
                    self.assertEqual(overlay.bounds(window, (0, 0, 3000, 1300), anchor=anchor),
                                     (left, top, right - left, bottom - top))

    def test_all_presets_through_renderer_and_nexus_service_entry_points(self):
        runtime = importlib.import_module("resources.lib.runtime")
        overlay = importlib.import_module("resources.lib.overlay")
        self.preferences.update(lens_enabled=True, settle_before_reading=True,
                                display_timeout=1, text_size=3, display_mode="future-mode")
        self.core.executebuiltin = Mock()
        sys.modules["xbmcvfs"].translatePath = lambda path: str(self.profile / path.rsplit("/", 1)[-1])
        (self.profile / "tiredeye-renderer.heartbeat").touch()
        expected = {
            0: ((1818, 44), (1350, 36)),
            1: ((42, 44), (42, 44)),
            2: ((1814, 44), (1344, 44)),
            3: ((42, 972), (42, 885)),
            4: ((1814, 972), (1344, 885)),
            5: ((928, 44), (693, 44)),
            6: ((42, 508), (42, 464)),
            7: ((1814, 508), (1344, 464)),
            8: ((928, 972), (693, 885)),
        }
        for nexus in (False, True):
            self.labels["System.BuildVersion"] = "20.5" if nexus else "21.3"
            for preset, (icon_xy, end_xy) in expected.items():
                with self.subTest(nexus=nexus, preset=preset):
                    self.preferences["overlay_corner"] = preset
                    self.preferences["show_magnifier_icon"] = False
                    home, window = Mock(), Mock()
                    home.getProperty.return_value = ""
                    self.gui.Window = lambda wid: home if wid == 10000 else window
                    icon_setting_at_draw = []

                    def image(*_):
                        icon_setting_at_draw.append(self.preferences["show_magnifier_icon"])
                        return Mock()

                    self.gui.ControlImage = Mock(side_effect=image)
                    now = [0]
                    ticks = iter(((.1, False), (.2, True), (.3, False), (1.2, False), (1.35, False),
                                  (1.6, False), (6.7, False), (6.8, True), (6.9, False)))

                    def next_tick(_):
                        moment = next(ticks, None)
                        if moment is None:
                            return True
                        now[0], self.preferences["show_magnifier_icon"] = moment
                        return False

                    self.monitor.waitForAbort.side_effect = next_tick
                    self.core.getCondVisibility = lambda label: label == "System.IdleTime(1)" and now[0] >= 1.2
                    state = (10025, 0, "control", "Movie", "", ("Off", 0), 175, "")
                    clock = SimpleNamespace(monotonic=lambda: now[0])
                    with patch.object(
                        runtime, "focus", return_value=state
                    ), patch.object(runtime, "snapshot", return_value="same"), patch.object(
                        runtime, "time", clock
                    ), patch.object(overlay, "time", clock), patch.object(overlay, "fit", side_effect=lambda _, s, *a: s):
                        self.invoke("service.py" if nexus else "renderer.py")

                    self.core.log.assert_not_called()
                    waiting, expansion, minimized = [call.args for call in self.gui.ControlImage.call_args_list]
                    self.assertEqual(icon_setting_at_draw, [True, False, True])
                    self.assertTrue(self.preferences["lens_enabled"])
                    self.assertEqual(waiting[:4], (*icon_xy, 64, 64))
                    self.assertEqual(minimized, waiting)
                    self.assertEqual(window.removeControl.call_count, 3)
                    card = window.addControl.call_args_list[1].args[0]
                    if nexus:
                        condition, = card.setVisibleCondition.call_args.args
                        self.assertIn("System.AddonIsEnabled", condition)
                        self.assertIn("local.tiredeye.generation", condition)
                        self.assertNotIn("TiredEyePosition.xml", condition)
                    else:
                        card.setVisibleCondition.assert_not_called()
                    sizes = zip(card.setWidth.call_args_list, card.setHeight.call_args_list)
                    frames = [expansion[:4]] + [(*xy.args, w.args[0], h.args[0])
                                                  for xy, (w, h) in zip(card.setPosition.call_args_list, sizes)]
                    self.assertEqual(frames[-1], (*end_xy, 534, 151))
                    self.assertEqual(len(frames), 3)
                    if preset in EDGE_CENTERS:
                        ax, ay = EDGE_CENTERS[preset]
                        for x, y, w, h in frames:
                            self.assertAlmostEqual(x + ax * w, 42 + ax * 1836, delta=.5)
                            self.assertAlmostEqual(y + ay * h, 44 + ay * 992, delta=.5)
                    if preset == 8:
                        self.assertGreater(frames[0][1], frames[1][1])
                        self.assertGreater(frames[1][1], frames[2][1])
                    self.assertFalse(list(self.profile.glob("positions*.json")))
                    self.addon.getAddonInfo.assert_not_called()

    def test_upgrade_uses_saved_preset_or_default_and_never_opens_position_records(self):
        runtime = importlib.import_module("resources.lib.runtime")
        overlay = importlib.import_module("resources.lib.overlay")
        overlay.Image.new.return_value.height = 310
        self.core.executebuiltin = Mock()
        sys.modules["xbmcvfs"].translatePath = lambda path: str(self.profile / path.rsplit("/", 1)[-1])
        (self.profile / "tiredeye-renderer.heartbeat").touch()
        records = {
            self.profile / "positions-by-window.json": b'{"version":1,"default":[0.3,0.4],"windows":{"skin.estuary":{"10025":[0.8,0.5]}}}\n',
            self.profile / "positions.json": b'earlier position format\n',
        }
        for path, payload in records.items():
            path.write_bytes(payload)
        open_path = Path.open

        def deny_position_access(path, *args, **kwargs):
            if path.name in {record.name for record in records}:
                self.fail(f"unexpected access to {path.name}")
            return open_path(path, *args, **kwargs)

        for nexus in (False, True):
            self.labels["System.BuildVersion"] = "20.5" if nexus else "21.3"
            for old_mode in (1, 2):
                for preset, expected in ((3, (42, 726)), (7, (1268, 385)),
                                         (None, (1268, 132)), (-1, (1268, 132)), (9, (1268, 132))):
                    with self.subTest(nexus=nexus, old_mode=old_mode, preset=preset):
                        self.preferences.update(lens_enabled=True, placement_mode=old_mode,
                                                show_magnifier_icon=False)
                        if preset is None:
                            self.preferences.pop("overlay_corner", None)
                        else:
                            self.preferences["overlay_corner"] = preset
                        saved = self.preferences.copy()
                        self.addon.getSettingInt = Mock(side_effect=lambda key: self.preferences.get(key, 0))
                        home, window = Mock(), Mock()
                        home.getProperty.return_value = ""
                        window.getFocus.side_effect = ListControl
                        self.gui.Window = lambda wid: home if wid == 10000 else window
                        self.gui.ControlImage = Mock()
                        self.monitor.waitForAbort.side_effect = [False, False, True]
                        clock = SimpleNamespace(monotonic=Mock(side_effect=[0, .1, .4]))
                        with patch.object(runtime, "time", clock), patch.object(
                            Path, "open", deny_position_access
                        ), patch.object(overlay, "text_width", side_effect=lambda _, text, font: 10 * len(text)):
                            self.invoke("service.py" if nexus else "renderer.py")
                        self.core.log.assert_not_called()
                        self.gui.ControlImage.assert_called_once()
                        self.assertEqual(self.gui.ControlImage.call_args.args[:2], expected)
                        self.assertEqual(self.preferences, saved)
                        self.assertNotIn("placement_mode", [call.args[0] for call in self.addon.getSettingInt.call_args_list])
        for path, payload in records.items():
            self.assertEqual(path.read_bytes(), payload)
        self.addon.getAddonInfo.assert_not_called()
        self.addon.setSettingBool.assert_not_called()

    def test_renderers_observe_one_focus_change_without_issuing_navigation(self):
        runtime = importlib.import_module("resources.lib.runtime")
        self.preferences.update(lens_enabled=True, settle_before_reading=True, overlay_corner=8)
        self.core.executebuiltin = Mock()
        sys.modules["xbmcvfs"].translatePath = lambda path: str(self.profile / path.rsplit("/", 1)[-1])
        (self.profile / "tiredeye-renderer.heartbeat").touch()

        for nexus in (False, True):
            with self.subTest(nexus=nexus):
                self.labels.update({"System.BuildVersion": "20.5" if nexus else "21.3",
                                    "ListItem.Label": "A Map of Stars", "Container.CurrentItem": "1"})
                home, listing = Mock(), Mock()
                home.getProperty.return_value = ""
                listing.getFocus.side_effect = ListControl
                self.gui.Window = lambda wid: home if wid == 10000 else listing
                panel = Mock()
                panel.return_value.auto_minimize_due.return_value = False
                clock = SimpleNamespace(monotonic=Mock(side_effect=[0, .1, 1.2, 1.4, 2.5]))
                ticks = iter(range(4))

                def advance(_):
                    tick = next(ticks, None)
                    if tick == 2:
                        self.labels.update({"ListItem.Label": "Harbor Lights", "Container.CurrentItem": "2"})
                    self.core.getCondVisibility = lambda label: label == "System.IdleTime(1)" and tick in (1, 3)
                    return tick is None

                self.monitor.waitForAbort.side_effect = advance
                self.core.executebuiltin.reset_mock()
                with patch.object(runtime, "time", clock), patch.object(runtime, "Panel", panel):
                    self.invoke("service.py" if nexus else "renderer.py")
                self.assertEqual([call.args[1][3] for call in panel.call_args_list],
                                 ["A Map of Stars", "Harbor Lights"])
                self.assertEqual(panel.return_value.close.call_count, 2)
                self.assertEqual(self.labels["Container.CurrentItem"], "2")
                listing.setFocus.assert_not_called()
                listing.setFocusId.assert_not_called()
                builtins = [call.args[0] for call in self.core.executebuiltin.call_args_list]
                self.assertTrue(all(command.startswith("ClearProperty(") for command in builtins))
                self.core.log.assert_not_called()
