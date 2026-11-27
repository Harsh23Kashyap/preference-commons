import unittest
from src.study import best_candidate, ranked_distance


class SelectionTests(unittest.TestCase):
    def item(self, rho, gamma, worst, pooled):
        return {'rho': rho, 'gamma': gamma,
                'development': {'worst_all_group_win_rate': worst, 'pooled_win_rate': pooled}}

    def test_pooled_gate_precedes_worst_score_and_test_fields_are_unused(self):
        acceptable = self.item(.4, 0, .35, .45)
        infeasible = self.item(.9, 0, .49, .40)
        infeasible['test'] = {'best_score': 1}
        selected, gate = best_candidate([acceptable, infeasible], .43)
        self.assertIs(selected, acceptable)
        self.assertTrue(gate)

    def test_failed_gate_selects_least_violation_and_reports_failure(self):
        first = self.item(.4, .25, .35, .40)
        second = self.item(.4, .5, .45, .39)
        selected, gate = best_candidate([first, second], .43)
        self.assertIs(selected, first)
        self.assertFalse(gate)

    def test_ties_prefer_less_ambiguity_and_order_distance_is_normalized(self):
        candidates = [self.item(.4, .5, .4, .45), self.item(.4, .25, .4, .45)]
        self.assertEqual(best_candidate(candidates, .43)[0]['gamma'], .25)
        self.assertEqual(ranked_distance([0, 1, 2], [2, 1, 0]), 1)
        self.assertEqual(ranked_distance([0, 1, 2], [0, 1, 2]), 0)


if __name__ == '__main__':
    unittest.main()
