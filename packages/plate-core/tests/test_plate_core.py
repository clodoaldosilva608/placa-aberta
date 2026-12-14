import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plate_core import PlateFormat, PlateVoter, VoteStatus, classify, correct, is_valid, normalize


class FormatsTest(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("abc-1d23"), "ABC1D23")
        self.assertEqual(normalize(" ABC 1234 "), "ABC1234")

    def test_classify(self):
        self.assertIs(classify("ABC1234"), PlateFormat.OLD)
        self.assertIs(classify("ABC1D23"), PlateFormat.MERCOSUL)
        self.assertIsNone(classify("AB12345"))
        self.assertIsNone(classify("ABC123"))
        self.assertTrue(is_valid("abc1d23"))
        self.assertFalse(is_valid("1234567"))

    def test_correct_clean(self):
        c = correct("ABC1D23", 0.95)
        self.assertEqual((c.plate, c.corrections), ("ABC1D23", 0))
        self.assertAlmostEqual(c.confidence, 0.95)

    def test_correct_confusions_by_position(self):
        # 0 lido onde exige letra; S lido onde exige dígito
        self.assertEqual(correct("A8C1234").plate, "ABC1234")   # 8->B
        self.assertEqual(correct("ABC12S4").plate, "ABC1254")   # S->5
        self.assertEqual(correct("ABC1D2O").plate, "ABC1D20")   # O->0
        self.assertEqual(correct("0BC1D23").plate, "OBC1D23")   # 0->O

    def test_correct_prefers_fewer_corrections(self):
        # Posição 4 é o que separa os formatos: dígito = antigo, letra = Mercosul
        self.assertIs(correct("ABC1523").format, PlateFormat.OLD)
        self.assertIs(correct("ABC1S23").format, PlateFormat.MERCOSUL)

    def test_correct_rejects_impossible(self):
        self.assertIsNone(correct("ABC12"))      # curta
        self.assertIsNone(correct("ABC12345"))   # longa
        self.assertIsNone(correct("1234567"))    # sem letras corrigíveis
        self.assertIsNone(correct(""))

    def test_correction_penalizes_confidence(self):
        clean = correct("ABC1234", 1.0)
        fixed = correct("A8C1234", 1.0)
        self.assertLess(fixed.confidence, clean.confidence)


class VotingTest(unittest.TestCase):
    def test_confirms_after_min_votes(self):
        voter = PlateVoter(min_votes=3)
        r1 = voter.observe(1, "ABC1D23", 0.9, now=0.0)
        r2 = voter.observe(1, "ABC1D23", 0.9, now=0.1)
        r3 = voter.observe(1, "ABC1D23", 0.9, now=0.2)
        self.assertIs(r1.status, VoteStatus.UNCERTAIN)
        self.assertIs(r2.status, VoteStatus.UNCERTAIN)
        self.assertIs(r3.status, VoteStatus.CONFIRMED)
        self.assertEqual(r3.plate, "ABC1D23")
        self.assertTrue(r3.newly_confirmed)

    def test_newly_confirmed_only_once(self):
        voter = PlateVoter(min_votes=2)
        voter.observe(1, "ABC1234", 0.9, now=0.0)
        self.assertTrue(voter.observe(1, "ABC1234", 0.9, now=0.1).newly_confirmed)
        self.assertFalse(voter.observe(1, "ABC1234", 0.9, now=0.2).newly_confirmed)

    def test_divergent_readings_do_not_confirm_wrong_plate(self):
        # Caso do vídeo de referência: mesmo veículo, leituras divergentes.
        voter = PlateVoter(min_votes=3)
        voter.observe(7, "EIR9A07", 0.8, now=0.0)
        voter.observe(7, "EIR0A67", 0.8, now=0.1)
        r = voter.observe(7, "EIR9A07", 0.8, now=0.2)
        self.assertIs(r.status, VoteStatus.UNCERTAIN)
        self.assertIsNone(r.plate)
        r = voter.observe(7, "EIR9A07", 0.8, now=0.3)
        self.assertIs(r.status, VoteStatus.CONFIRMED)
        self.assertEqual(r.plate, "EIR9A07")

    def test_low_confidence_never_confirms(self):
        voter = PlateVoter(min_votes=2, min_mean_confidence=0.6)
        voter.observe(1, "ABC1234", 0.4, now=0.0)
        r = voter.observe(1, "ABC1234", 0.4, now=0.1)
        self.assertIs(r.status, VoteStatus.UNCERTAIN)

    def test_invalid_reading_counts_nothing(self):
        voter = PlateVoter(min_votes=1)
        r = voter.observe(1, "??", 0.99, now=0.0)
        self.assertIs(r.status, VoteStatus.UNCERTAIN)
        self.assertEqual(r.votes, 0)

    def test_tracks_are_independent_and_expire(self):
        voter = PlateVoter(min_votes=2, track_ttl_seconds=10.0)
        voter.observe(1, "ABC1234", 0.9, now=0.0)
        voter.observe(2, "XYZ9K87", 0.9, now=0.0)
        # track 1 expira; a leitura seguinte recomeça a contagem
        r = voter.observe(1, "ABC1234", 0.9, now=100.0)
        self.assertIs(r.status, VoteStatus.UNCERTAIN)
        self.assertEqual(r.votes, 1)


if __name__ == "__main__":
    unittest.main()


class TestMultiplasPlacasMesmoTrack(unittest.TestCase):
    def test_segunda_placa_confirma_apos_primeira(self):
        v = PlateVoter(min_votes=3, min_mean_confidence=0.60)
        for _ in range(3):
            r1 = v.observe(1, "EIR9A07", 0.75)
        self.assertTrue(r1.newly_confirmed)
        for _ in range(3):
            r2 = v.observe(1, "ABC1D23", 0.75)
        self.assertEqual(r2.plate, "ABC1D23")
        self.assertTrue(r2.newly_confirmed)
