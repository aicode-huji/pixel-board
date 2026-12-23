import unittest

from game import SIZE, WAIT, Game


class GameTest(unittest.TestCase):
    def setUp(self) -> None:
        self.now = 1000.0
        self.game = Game(clock=lambda: self.now)

    def color_at(self, x: int, y: int) -> str:
        return self.game.pixels[y * SIZE + x]

    def test_paint_changes_one_pixel(self) -> None:
        self.assertIsNone(self.game.paint("dana", "dana", 3, 5, "#ef4444"))
        self.assertEqual(self.color_at(3, 5), "#ef4444")
        self.assertEqual(self.game.pixels.count("#ef4444"), 1)

    def test_must_wait_between_pixels(self) -> None:
        self.game.paint("dana", "dana", 0, 0, "#ef4444")
        self.assertIsNotNone(self.game.paint("dana", "dana", 1, 0, "#ef4444"))
        self.assertEqual(self.color_at(1, 0), "#ffffff")

    def test_can_paint_again_after_the_wait(self) -> None:
        self.game.paint("dana", "dana", 0, 0, "#ef4444")
        self.now += WAIT
        self.assertIsNone(self.game.paint("dana", "dana", 1, 0, "#ef4444"))

    def test_players_wait_separately(self) -> None:
        self.game.paint("dana", "dana", 0, 0, "#ef4444")
        self.assertIsNone(self.game.paint("omer", "omer", 1, 0, "#1d4ed8"))

    def test_a_new_pixel_is_safe_for_a_second(self) -> None:
        self.game.paint("dana", "dana", 0, 0, "#ef4444")
        self.assertIn("dana was first", self.game.paint("omer", "omer", 0, 0, "#1d4ed8") or "")
        self.assertEqual((self.color_at(0, 0), self.game.owners[0]), ("#ef4444", "dana"))
        self.assertIsNone(self.game.paint("omer", "omer", 1, 0, "#1d4ed8"))
        self.now += 1
        self.assertIsNone(self.game.paint("noa", "noa", 0, 0, "#facc15"))
        self.assertEqual((self.color_at(0, 0), self.game.owners[0]), ("#facc15", "noa"))

    def test_top_painters_counts_pixels(self) -> None:
        self.game.paint("dana", "dana", 0, 0, "#ef4444")
        self.assertEqual(self.game.top_painters(), [("dana", "1")])


if __name__ == "__main__":
    unittest.main()
