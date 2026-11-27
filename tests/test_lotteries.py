"""Independent finite-game checks; these are authored matrices, not observed preferences."""
import itertools
import unittest
import numpy as np
from scipy.optimize import linprog
from src.lotteries import solve_tv, robust_value, inner_weight_minimum, uncertain_payoffs, optimal_face_ranges


def tv_vertices(weights, radius):
    weights = np.asarray(weights, float)
    groups = len(weights)
    signs = np.array(list(itertools.product([-1., 1.], repeat=groups)))
    matrix = np.vstack([-np.eye(groups), signs])
    rhs = np.r_[np.zeros(groups), 2 * radius + signs @ weights]
    points = {}
    for active in itertools.combinations(range(len(matrix)), groups - 1):
        a = np.vstack([np.ones(groups), matrix[list(active)]])
        b = np.r_[1., rhs[list(active)]]
        if np.linalg.matrix_rank(a) != groups:
            continue
        point = np.linalg.solve(a, b)
        if np.max(matrix @ point - rhs) < 1e-8:
            points[tuple(np.round(point, 11))] = point
    if not points:
        raise AssertionError('Reference vertex enumeration found no points')
    return list(points.values())


def reference_lottery(payoffs, weights, radius):
    models = payoffs.shape[1]
    constraints = []
    for w in tv_vertices(weights, radius):
        matrix = np.einsum('k,kij->ij', w, payoffs)
        constraints.extend([np.r_[-matrix[:, j], 1] for j in range(models)])
    answer = linprog(np.r_[np.zeros(models), -1], A_ub=constraints,
                     b_ub=np.zeros(len(constraints)), A_eq=[np.r_[np.ones(models), 0]],
                     b_eq=[1], bounds=[(0, None)] * models + [(None, None)], method='highs')
    if not answer.success:
        raise AssertionError(answer.message)
    return answer.x[:models], -answer.fun


class LotteryTests(unittest.TestCase):
    def test_condorcet_and_cycle_have_exact_known_answers(self):
        condorcet = np.array([[0, .6, .6], [-.6, 0, .6], [-.6, -.6, 0]])
        cycle = np.array([[0, .6, -.6], [-.6, 0, .6], [.6, -.6, 0]])
        for matrix, expected in [(condorcet, [1, 0, 0]), (cycle, [1/3, 1/3, 1/3])]:
            result = solve_tv(matrix[None], [1], .5)
            np.testing.assert_allclose(result['probability'], expected, atol=1e-8)
            self.assertAlmostEqual(result['value'], 0)

    def test_dual_matches_separate_vertex_program(self):
        rng = np.random.default_rng(19)
        for groups in [1, 2, 3, 4]:
            for models in [2, 3, 5]:
                matrix = rng.uniform(-1, 1, size=(groups, models, models))
                matrix = (matrix - matrix.transpose(0, 2, 1)) / 2
                counts = rng.integers(0, 50, size=matrix.shape)
                counts = counts + counts.transpose(0, 2, 1)
                weights = rng.dirichlet(np.ones(groups))
                for strength in [0, .5]:
                    payoffs = uncertain_payoffs(matrix, counts, strength)
                    for radius in [0, .2, .7, 1]:
                        result = solve_tv(payoffs, weights, radius)
                        _, reference = reference_lottery(payoffs, weights, radius)
                        self.assertAlmostEqual(result['value'], reference, places=7)
                        self.assertGreaterEqual(result['value'], -1 - 1e-8)
                        self.assertLessEqual(result['value'], 1e-8)

    def test_mass_transport_matches_direct_weight_lp(self):
        rng = np.random.default_rng(123)
        for groups in [2, 3, 4]:
            for _ in range(20):
                values, weights = rng.uniform(-1, 1, groups), rng.dirichlet(np.ones(groups))
                radius = rng.uniform()
                direct, w = inner_weight_minimum(values, weights, radius)
                reference = min(point @ values for point in tv_vertices(weights, radius))
                self.assertAlmostEqual(direct, reference, places=8)
                self.assertLessEqual(np.abs(w - weights).sum() / 2, radius + 1e-10)

    def test_uncertainty_is_off_diagonal_and_gamma_zero_is_exact(self):
        matrix = np.array([[[0, .5, -.2], [-.5, 0, .1], [.2, -.1, 0]]])
        counts = np.zeros_like(matrix)
        np.testing.assert_array_equal(uncertain_payoffs(matrix, counts, 0), matrix)
        lower = uncertain_payoffs(matrix, counts, 1)
        np.testing.assert_array_equal(np.diagonal(lower, axis1=1, axis2=2), [[0, 0, 0]])
        self.assertEqual(lower[0, 0, 1], -.5)
        self.assertEqual(lower[0, 1, 0], -1)
        self.assertTrue(np.all(lower <= matrix))

    def test_column_reduction_matches_skew_interval_minimization(self):
        rng = np.random.default_rng(8)
        models = 4
        matrix = rng.uniform(-.7, .7, (models, models))
        matrix = (matrix - matrix.T) / 2
        counts = np.full((1, models, models), 3)
        lower = uncertain_payoffs(matrix[None], counts, .5)[0]
        p = rng.dirichlet(np.ones(models))
        edges = list(itertools.combinations(range(models), 2))
        bounds = [(lower[i, j], -lower[j, i]) for i, j in edges]
        for opponent in range(models):
            cost = [p[i] if j == opponent else -p[j] if i == opponent else 0 for i, j in edges]
            result = linprog(cost, bounds=bounds, method='highs')
            self.assertTrue(result.success)
            self.assertAlmostEqual(result.fun, p @ lower[:, opponent], places=9)

    def test_nonunique_face_is_not_an_arbitrary_selected_vector(self):
        zeros = np.zeros((2, 3, 3))
        result = solve_tv(zeros, [.2, .8], .5)
        ranges = optimal_face_ranges(zeros, [.2, .8], .5, result['value'])
        np.testing.assert_allclose(ranges, np.tile([0, 1], (3, 1)), atol=1e-7)

    def test_exact_clone_projection_preserves_value(self):
        cycle = np.array([[0, .6, -.6], [-.6, 0, .6], [.6, -.6, 0]])
        original = np.stack([cycle, cycle * .7])
        expanded = original[:, [0, 1, 2, 0]][:, :, [0, 1, 2, 0]]
        first = solve_tv(original, [.6, .4], .8)
        cloned = solve_tv(expanded, [.6, .4], .8)
        projected = cloned['probability'][:3].copy()
        projected[0] += cloned['probability'][3]
        self.assertAlmostEqual(robust_value(projected, original, [.6, .4], .8)[0], first['value'], places=8)
        self.assertAlmostEqual(cloned['value'], first['value'], places=8)

    def test_more_uncertainty_cannot_increase_fitted_game_value(self):
        matrix = np.array([[[0, .6, .2], [-.6, 0, .4], [-.2, -.4, 0]],
                           [[0, -.5, -.3], [.5, 0, .7], [.3, -.7, 0]]])
        counts = np.full_like(matrix, 4)
        values = [solve_tv(uncertain_payoffs(matrix, counts, gamma), [.5, .5], .6)['value']
                  for gamma in [0, .25, .5, 1]]
        self.assertTrue(all(a >= b - 1e-8 for a, b in zip(values, values[1:])))

    def test_known_clone_expands_the_existing_interval_payoffs(self):
        cycle = np.array([[0, .6, -.6], [-.6, 0, .6], [.6, -.6, 0]])
        lower = uncertain_payoffs(cycle[None], np.full((1, 3, 3), 4), .5)
        expanded = lower[:, [0, 1, 2, 0]][:, :, [0, 1, 2, 0]]
        original = solve_tv(lower, [1], 1)
        cloned = solve_tv(expanded, [1], 1)
        projection = cloned['probability'][:3].copy()
        projection[0] += cloned['probability'][3]
        self.assertEqual(expanded[0, 0, 3], 0)
        self.assertAlmostEqual(original['value'], cloned['value'], places=8)
        self.assertAlmostEqual(robust_value(projection, lower, [1], 1)[0], original['value'], places=8)

    def test_label_permutation_preserves_value_and_optimal_face(self):
        matrix = np.array([[[0, .6, .2], [-.6, 0, .4], [-.2, -.4, 0]],
                           [[0, -.5, -.3], [.5, 0, .7], [.3, -.7, 0]]])
        permutation = [2, 0, 1]
        changed = matrix[:, permutation][:, :, permutation]
        first, second = solve_tv(matrix, [.3, .7], .6), solve_tv(changed, [.3, .7], .6)
        self.assertAlmostEqual(first['value'], second['value'], places=8)
        a = optimal_face_ranges(matrix, [.3, .7], .6, first['value'])
        b = optimal_face_ranges(changed, [.3, .7], .6, second['value'])
        np.testing.assert_allclose(a[permutation], b, atol=5e-6)

    def test_paper_population_mixture_counterexample(self):
        a = np.array([[0, -1, -1], [1, 0, -1], [1, 1, 0]])
        b = np.array([[0, -1, -1], [1, 0, 1], [1, -1, 0]])
        c = np.array([[0, 0, 1], [0, 0, 0], [-1, 0, 0]])
        shared = np.array([0, .5, .5])
        for family in [np.stack([a, b]), np.stack([a, c])]:
            optimum = solve_tv(family, [.5, .5], 1)
            self.assertAlmostEqual(robust_value(shared, family, [.5, .5], 1)[0], optimum['value'], places=8)
        mixture = np.stack([a, (a + b) / 2, (a + c) / 2, (b + c) / 2])
        before = robust_value(shared, mixture, np.full(4, .25), 1)[0]
        after = robust_value([0, 1/3, 2/3], mixture, np.full(4, .25), 1)[0]
        self.assertAlmostEqual(before, -.5)
        self.assertAlmostEqual(after, -1/3)
        self.assertGreater(after, before)


if __name__ == '__main__':
    unittest.main()
