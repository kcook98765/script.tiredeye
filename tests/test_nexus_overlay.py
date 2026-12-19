"""Guard the recovery path from touching another add-on's native controls."""
import importlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "script.tiredeye"))


class OverlayOwnerTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        badge = self.root / "sample.png"
        badge.write_bytes(b"fixture")
        controls = Mock()
        self.gui = SimpleNamespace(ControlImage=type("TestImage", (), {}), Window=lambda _: controls,
                                   getCurrentWindowId=lambda: 10025, getCurrentWindowDialogId=lambda: 9999)
        self.controls = controls
        self.core = SimpleNamespace(executebuiltin=Mock(), getInfoLabel=Mock(return_value=""))
        self.values = {}
        home = SimpleNamespace(setProperty=self.values.__setitem__,
                               clearProperty=lambda k: self.values.pop(k, None),
                               getProperty=lambda k: self.values.get(k, ""))
        with patch.dict(sys.modules, {"xbmc": self.core, "xbmcgui": self.gui}):
            sys.modules.pop("resources.lib.nexus_overlay", None)
            module = importlib.import_module("resources.lib.nexus_overlay")
        self.owner = module.OverlayOwner(home, self.root, badge)
        self.addCleanup(self.owner._marker.cleanup)

    def test_remove_only_the_same_window_and_owned_texture(self):
        key = "local.tiredeye.retired.10025"
        own = self.root / "focus-plot-unit-test"
        self.values[key] = f"3001:{own}"
        image = self.gui.ControlImage()
        self.controls.getControl.return_value = image
        self.core.getInfoLabel.return_value = str(own / "1.png")
        self.owner.reclaim(10025)
        self.controls.getControl.assert_called_once_with(3001)
        self.controls.removeControl.assert_called_once_with(image)
        self.assertNotIn(key, self.values)

    def test_reused_control_id_with_different_texture_is_left_alone(self):
        self.values["local.tiredeye.retired.10025"] = f"3001:{self.root / 'focus-plot-unit-test'}"
        self.core.getInfoLabel.return_value = str(self.root / "unrelated" / "background.png")
        self.owner.reclaim(10025)
        self.controls.getControl.assert_not_called()

    def test_shutdown_queues_property_cleanup_and_does_not_touch_gui(self):
        self.owner.close()
        self.controls.removeControl.assert_not_called()
        self.assertEqual([call.args[0] for call in self.core.executebuiltin.call_args_list], [
            "ClearProperty(local.tiredeye.generation,home)",
            "ClearProperty(local.tiredeye.active,home)",
        ])
        self.assertFalse(Path(self.owner.directory).exists())
