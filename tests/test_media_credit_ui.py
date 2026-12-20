import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DAY_FOUR = ROOT / "data/rutinas_autocontenidas/canonicas/Rutina_Dia_4_Pierna_Equilibrio_V1.html"
sys.path.insert(0, str(ROOT / "scripts"))
import build_day4_canonical as day4_builder


class ExerciseMediaCreditUiTests(unittest.TestCase):
    def test_day_four_builder_omits_inline_smith_credits(self):
        index, item = next(
            (index, item)
            for index, item in enumerate(day4_builder.EXERCISES)
            if item["repo"] == "smith-rdl-v2"
        )
        card = day4_builder.build_card(item, index)

        self.assertIn("ANIMACIÓN VECTORIAL · CICLO COMPLETO", card)
        self.assertNotIn("exerciseArtworkCredit", card)
        self.assertNotIn("Bryl Lim", card)
        self.assertNotIn("Écorché", card)

    def test_smith_rdl_exercise_has_no_inline_credit_cards(self):
        source = DAY_FOUR.read_text(encoding="utf-8")
        title = '<div class="exTitle">PESO MUERTO RUMANO EN SMITH</div>'
        title_at = source.index(title)
        card_start = source.rfind('<article class="card"', 0, title_at)
        card_end = source.index("</article>", title_at) + len("</article>")
        card = source[card_start:card_end]

        self.assertIn("ANIMACIÓN VECTORIAL · CICLO COMPLETO", card)
        self.assertNotIn("exerciseArtworkCredit", card)
        self.assertNotIn("Bryl Lim", card)
        self.assertNotIn("Écorché", card)

    def test_home_footer_keeps_required_artwork_attribution_and_license(self):
        source = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("Créditos visuales:", source)
        self.assertIn("Bryl Lim · Workout Guide", source)
        self.assertIn("creativecommons.org/licenses/by-sa/4.0/", source)


if __name__ == "__main__":
    unittest.main()
