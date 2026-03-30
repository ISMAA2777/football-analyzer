import numpy as np
from scipy.stats import poisson


MAX_GOALS = 7


def poisson_match_probs(lambda1, lambda2, max_goals=MAX_GOALS):
    """Build a score probability matrix using independent Poisson distributions.

    lambda1: expected goals for team 1 (home)
    lambda2: expected goals for team 2 (away)

    Returns a numpy matrix where matrix[i][j] = P(team1 scores i, team2 scores j).
    """
    team1_probs = np.array([poisson.pmf(i, lambda1) for i in range(max_goals)])
    team2_probs = np.array([poisson.pmf(j, lambda2) for j in range(max_goals)])
    return np.outer(team1_probs, team2_probs)


def over_under_probs(score_matrix):
    """Calculate Over/Under probabilities from the score matrix."""
    results = {}
    for threshold in [1.5, 2.5, 3.5]:
        over_prob = 0.0
        for i in range(score_matrix.shape[0]):
            for j in range(score_matrix.shape[1]):
                if i + j > threshold:
                    over_prob += score_matrix[i][j]
        results[threshold] = over_prob
    return results
