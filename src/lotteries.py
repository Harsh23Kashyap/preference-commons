"""Independent finite LP implementation of the paper's TV-weight robust lottery."""
from time import perf_counter
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack


def validate(payoffs, weights, radius):
    payoffs, weights = np.asarray(payoffs, float), np.asarray(weights, float)
    if payoffs.ndim != 3 or payoffs.shape[1] != payoffs.shape[2]:
        raise ValueError('Payoffs must have group/model/model shape')
    if weights.shape != (len(payoffs),) or np.any(weights < 0) or not np.isclose(weights.sum(), 1):
        raise ValueError('Group weights must form a simplex')
    if not 0 <= radius <= 1 or not np.all(np.isfinite(payoffs)) or np.max(np.abs(payoffs)) > 1 + 1e-10:
        raise ValueError('Invalid radius or payoff')
    return payoffs, weights


def lp_problem(payoffs, weights, radius):
    payoffs, weights = validate(payoffs, weights, radius)
    groups, models, _ = payoffs.shape
    t = models
    mu = models + 1
    lam = mu + models
    gamma = lam + models
    variables = gamma + groups * models
    row_index, columns, coefficients, bounds_rhs = [], [], [], []

    def inequality(terms, rhs=0):
        row = len(bounds_rhs)
        for column, value in terms:
            if value:
                row_index.append(row)
                columns.append(column)
                coefficients.append(value)
        bounds_rhs.append(rhs)

    for opponent in range(models):
        gi = gamma + opponent * groups
        inequality([(t, 1), (mu + opponent, -1), (lam + opponent, 2 * radius)]
                   + [(gi + group, -weight) for group, weight in enumerate(weights)])
        for group in range(groups):
            inequality([(mu + opponent, 1), (gi + group, 1)]
                       + [(model, -payoffs[group, model, opponent]) for model in range(models)])
            inequality([(gi + group, 1), (lam + opponent, -1)])
            inequality([(gi + group, -1), (lam + opponent, -1)])
    matrix = coo_matrix((coefficients, (row_index, columns)), shape=(len(bounds_rhs), variables)).tocsr()
    equality = coo_matrix((np.ones(models), (np.zeros(models, int), np.arange(models))), shape=(1, variables)).tocsr()
    bounds = [(0, None)] * models + [(None, None)] + [(None, None)] * models + [(0, None)] * models + [(None, None)] * (models * groups)
    objective = np.zeros(variables)
    objective[t] = -1
    return objective, matrix, np.asarray(bounds_rhs), equality, bounds


def inner_weight_minimum(values, weights, radius):
    """Separate mass-transport evaluation; it does not use the LP dual variables."""
    values, mass = np.asarray(values, float), np.asarray(weights, float).copy()
    order = np.argsort(values, kind='stable')
    low, high, remaining = 0, len(order) - 1, float(radius)
    while remaining > 1e-13 and low < high:
        receiver, donor = order[low], order[high]
        if values[donor] <= values[receiver] + 1e-14:
            break
        moved = min(remaining, mass[donor], 1 - mass[receiver])
        mass[donor] -= moved
        mass[receiver] += moved
        remaining -= moved
        if mass[donor] <= 1e-13:
            high -= 1
        if mass[receiver] >= 1 - 1e-13:
            low += 1
    return float(mass @ values), mass


def robust_value(probability, payoffs, weights, radius):
    conditional = np.einsum('i,kij->kj', probability, payoffs)
    values, adversaries = zip(*(inner_weight_minimum(conditional[:, opponent], weights, radius)
                               for opponent in range(conditional.shape[1])))
    opponent = int(np.argmin(values))
    return float(values[opponent]), opponent, np.asarray(adversaries[opponent])


def solve_tv(payoffs, weights, radius):
    started = perf_counter()
    objective, matrix, rhs, equality, bounds = lp_problem(payoffs, weights, radius)
    answer = linprog(objective, A_ub=matrix, b_ub=rhs, A_eq=equality, b_eq=[1], bounds=bounds,
                     method='highs-ds', options={'primal_feasibility_tolerance': 1e-9,
                                                 'dual_feasibility_tolerance': 1e-9})
    if not answer.success:
        raise ValueError(f'Lottery LP failed: {answer.message}')
    models = np.asarray(payoffs).shape[1]
    probability = np.maximum(answer.x[:models], 0)
    probability /= probability.sum()
    value, opponent, adversary = robust_value(probability, payoffs, weights, radius)
    violation = max(0, float(np.max(matrix @ answer.x - rhs)))
    if violation > 1e-7 or abs(value + answer.fun) > 1e-7:
        raise ValueError('Independent value or primal constraints disagree with LP')
    return {'probability': probability, 'value': value, 'worst_opponent': opponent,
            'worst_group_weights': adversary, 'lp_reported_value': float(-answer.fun),
            'maximum_primal_violation': violation, 'iterations': int(answer.nit),
            'solve_seconds': perf_counter() - started}


def uncertain_payoffs(margins, pair_counts, strength):
    margins, pair_counts = np.asarray(margins, float), np.asarray(pair_counts, float)
    if margins.shape != pair_counts.shape or np.any(pair_counts < 0) or not 0 <= strength <= 1:
        raise ValueError('Invalid count-aware uncertainty')
    if not np.allclose(margins, -margins.transpose(0, 2, 1)) or not np.allclose(pair_counts, pair_counts.transpose(0, 2, 1)):
        raise ValueError('Margins/counts must be skew/symmetric')
    width = 1 / np.sqrt(pair_counts + 1)
    models = margins.shape[1]
    width[:, np.arange(models), np.arange(models)] = 0
    lower = np.maximum(-1, margins - strength * width)
    lower[:, np.arange(models), np.arange(models)] = 0
    return lower


def optimal_face_ranges(payoffs, weights, radius, value, tolerance=1e-8, targets=None):
    objective, matrix, rhs, equality, bounds = lp_problem(payoffs, weights, radius)
    models = np.asarray(payoffs).shape[1]
    t = models
    extra = coo_matrix(([-1.], ([0], [t])), shape=(1, len(objective))).tocsr()
    matrix = vstack([matrix, extra], format='csr')
    rhs = np.r_[rhs, -(value - tolerance)]
    targets = np.eye(models) if targets is None else np.asarray(targets, float)
    ranges = []
    for target in targets:
        if target.shape != (models,):
            raise ValueError('An optimal-face target must match the model pool')
        extrema = []
        for direction in [1, -1]:
            cost = np.zeros_like(objective)
            cost[:models] = direction * target
            answer = linprog(cost, A_ub=matrix, b_ub=rhs, A_eq=equality, b_eq=[1], bounds=bounds, method='highs-ds')
            if not answer.success:
                raise ValueError('Optimal-face range failed')
            extrema.append(float(target @ answer.x[:models]))
        ranges.append([max(0, extrema[0]), min(1, extrema[1])])
    return np.asarray(ranges)
