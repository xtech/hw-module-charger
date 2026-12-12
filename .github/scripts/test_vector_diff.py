"""Regression checks for the KiDiff pages used by the offline viewer."""

from pathlib import Path
import runpy
import tempfile
import unittest

from PIL import Image


vector_diff = runpy.run_path(str(Path(__file__).with_name("vector-diff.py")))
RED = (255, 0, 0)
GREEN = (0, 255, 0)


class ChangeMapTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.page = self.work / "pages/diff-Schematic_root0.png"
        self.page.parent.mkdir()
        self.image = Image.new("RGB", (101, 79), "white")

    def compare(self, schematic=True):
        self.image.save(self.page)
        return vector_diff["change_map"](self.page, schematic)

    def test_rounding_noise_alone_clears_stale_schematic(self):
        self.image.putpixel((8, 8), (140, 138, 138))
        self.image.putpixel((20, 32), (78, 79, 78))
        self.image.save(self.page)
        output = self.work / "sch"
        output.mkdir()
        for extension in ("svg", "png"):
            (output / f"page-001.{extension}").touch()
        vector_diff["main"](self.work, output, "board")
        self.assertEqual(list(output.iterdir()), [])

    def test_export_timestamp_does_not_make_a_sheet_different(self):
        self.image.putpixel((10, 10), RED)
        self.image.save(self.page)
        output = self.work / "sch"
        output.mkdir()
        for revision in ("base", "proposed"):
            cache = self.work / "cache" / revision
            cache.mkdir(parents=True)
            self.image.save(cache / "Schematic_root.png")
            (cache / "board.svg").write_text(f'<svg><title>{revision}</title><path d="M0 0H50"/></svg>')
        vector_diff["main"](self.work, output, "board")
        self.assertEqual(list(output.iterdir()), [])

    def test_addition_cannot_tint_unchanged_ink_red(self):
        self.image.putpixel((5, 5), (128, 127, 127))
        self.image.putpixel((100, 78), GREEN)
        clips, boxes = self.compare()
        self.assertFalse(clips["removed"])
        self.assertTrue(clips["added"])
        self.assertEqual(len(boxes), 1)
        x, y, w, h = boxes[0]
        self.assertTrue(x <= 100 < x + w and y <= 78 < y + h)

    def test_nearby_edits_share_a_box_and_distant_edits_follow_page_order(self):
        self.image.putpixel((10, 60), RED)
        self.image.putpixel((80, 4), GREEN)
        self.image.putpixel((84, 6), RED)
        clips, boxes = self.compare()
        self.assertTrue(all(clips.values()))
        self.assertEqual(len(boxes), 2)
        self.assertLess(boxes[0][1], boxes[1][1])

    def test_faint_pcb_change_survives(self):
        self.image.putpixel((10, 8), (51, 50, 50))
        clips, boxes = self.compare(schematic=False)
        self.assertTrue(clips["removed"])
        self.assertFalse(clips["added"])
        self.assertEqual(len(boxes), 1)


if __name__ == "__main__":
    unittest.main()
