import unittest

from skills.paint_skill import PaintSkill


class PaintSkillTests(unittest.TestCase):
    def test_drawing_commands_match_in_english_and_italian(self) -> None:
        skill = PaintSkill()

        self.assertTrue(skill.matches("let's draw"))
        self.assertTrue(skill.matches("disegna"))

    def test_paint_commands_open_the_board_in_both_languages(self) -> None:
        skill = PaintSkill()

        english = skill.handle("let's draw", "en")
        italian = skill.handle("disegna", "it")

        self.assertEqual(english["action"], "paint_open")
        self.assertEqual(italian["action"], "paint_open")


if __name__ == "__main__":
    unittest.main()