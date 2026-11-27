import unittest
import numpy as np
from src.preferences import matrices, bt_fit, elo_fit, score_lottery


class PreferenceTests(unittest.TestCase):
    def test_ties_shrink_evidence_without_becoming_decisive_wins(self):
        wins = np.zeros((1, 2, 2)); wins[0, 0, 1] = 3; wins[0, 1, 0] = 1
        ties = np.zeros_like(wins); ties[0, 0, 1] = ties[0, 1, 0] = 2
        original, counts, _ = matrices(wins)
        neutral, neutral_counts, _ = matrices(wins, ties)
        self.assertAlmostEqual(original[0, 0, 1], 2 / 6)
        self.assertAlmostEqual(neutral[0, 0, 1], 2 / 8)
        self.assertEqual(counts[0, 0, 1], 4)
        self.assertEqual(neutral_counts[0, 0, 1], 6)

    def test_self_comparisons_have_zero_margin(self):
        wins = np.array([[[100., 3], [1, 20]]])
        matrix, _, weights = matrices(wins)
        np.testing.assert_array_equal(np.diagonal(matrix, axis1=1, axis2=2), [[0, 0]])
        score = bt_fit(wins)
        self.assertGreater(score[0], score[1])
        expected = bt_fit(np.array([[[0., 3], [1, 0]]]))
        np.testing.assert_allclose(score, expected, atol=1e-8)
        self.assertEqual(weights.tolist(), [1])

    def test_bt_known_symmetric_case_and_elo_self_skip(self):
        wins = np.array([[[0., 2, 2], [2, 0, 2], [2, 2, 0]]])
        np.testing.assert_allclose(bt_fit(wins), [0, 0, 0], atol=1e-8)
        row = {'a': 0, 'b': 0, 'winner': 'model_a', 'timestamp': 1, 'source_row': 0}
        np.testing.assert_array_equal(elo_fit([row], 2), [1000, 1000])

    def test_exposure_excludes_self_and_keeps_full_mass_denominator(self):
        p = np.array([.2, .3, .5])
        margins = np.zeros((2, 3, 3)); margins[:, 0, 1] = .1; margins[:, 1, 0] = -.1
        counts = np.zeros_like(margins); counts[:, 0, 1] = counts[:, 1, 0] = 1
        stats = [{'decisive_votes': 100, 'decisive_clusters': 50}] * 2
        result = score_lottery(p, margins, [.5, .5], counts, stats)
        self.assertEqual(result['group_worst_opponent'], [0, 0])
        np.testing.assert_allclose(result['group_missing_pair_exposure_at_worst_opponent'], [.5, .5])
        np.testing.assert_allclose(result['group_maximum_missing_pair_exposure'], [.5, .5])
        self.assertAlmostEqual(result['pooled_missing_pair_exposure_at_worst_opponent'], .5)
        np.testing.assert_allclose(result['group_missing_pair_fraction'], [4 / 6, 4 / 6])

    def test_insufficient_groups_are_inconclusive(self):
        matrix = np.zeros((2, 2, 2)); counts = np.ones_like(matrix)
        stats = [{'decisive_votes': 99, 'decisive_clusters': 50}, {'decisive_votes': 100, 'decisive_clusters': 50}]
        result = score_lottery([.5, .5], matrix, [.5, .5], counts, stats)
        self.assertIsNone(result['worst_eligible_group_win_rate'])
        self.assertEqual(result['eligible_groups'], [1])


if __name__ == '__main__':
    unittest.main()
