"""2Ship profile and HD resources, independent of user saves."""

import struct
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from ship_profile import profile


class TestProfile(unittest.TestCase):
    def test_controller_settings_and_save_policy(self):
        old = {"CVars": {"gSettings": {"Controllers": {"Port1": 42}}}}
        for fps in (30, 60):
            result = profile(old, fps)
            c = result["CVars"]
            self.assertEqual(c["gSettings"]["Controllers"]["Port1"], 42)
            self.assertEqual(c["gInterpolationFPS"], fps)
            self.assertEqual(c["gEnhancements"]["Saving"]["AutosaveInterval"], 5)
            self.assertNotIn("gCheats", c)
        self.assertNotIn("Window", old)
        with self.assertRaises(ValueError):
            profile({"ConfigVersion": 2}, 30)


class TestHD(unittest.TestCase):
    def test_texture_header(self):
        from PIL import Image
        from ship_hd import resource

        image = Image.new("RGBA", (16, 8), (2, 4, 17, 51))
        raw = resource(image)
        self.assertEqual(struct.unpack_from("<III", raw), (0, 0x4F544558, 1))
        self.assertEqual(
            struct.unpack_from("<IIIIffI", raw, 64), (1, 16, 8, 2, 1, 1, 512)
        )
        self.assertEqual(raw[92:], image.tobytes())

    @unittest.skipUnless((ROOT / "private/pc05/Vazir.o2r").exists(), "Requires PC mods")
    def test_mod_pair(self):
        from ship_hd import render, resource

        keys = []
        for mod, family in (("Vazir", "vazirmatn"), ("Arad", "arad")):
            with ZipFile(ROOT / f"private/pc05/{mod}.o2r") as z:
                self.assertEqual(len(z.namelist()), 251)
                keys.append(set(z.namelist()))
                self.assertEqual(len(keys[-1]), 251)
                self.assertEqual(
                    z.read("item_name_static/gItemNameBlueFireENGTex"),
                    resource(render("آتش آبی", family, 128, 16)),
                )
                self.assertEqual(
                    z.read("item_name_static/gItemNameFireArrowENGTex"),
                    resource(render("تیر آتشین", family, 128, 16)),
                )
                for key in z.namelist():
                    raw = z.read(key)
                    w, h = struct.unpack_from("<II", raw, 68)
                    self.assertEqual(len(raw), 92 + w * h * 4)
                    self.assertTrue(any(raw[95::4]), key)
        self.assertEqual(*keys)
