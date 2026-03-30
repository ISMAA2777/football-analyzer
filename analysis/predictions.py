from models.poisson import poisson_match_probs, over_under_probs


def calculate_predictions(form1, form2, standing1, standing2, h2h, team1_name, team2_name):
    """Calculate match predictions combining form, standings, and H2H.

    Returns dict with win probabilities, score predictions, over/under.
    """
    # ── Expected goals from form ──
    avg_gf1 = form1["avg_goals_for"]
    avg_ga1 = form1["avg_goals_against"]
    avg_gf2 = form2["avg_goals_for"]
    avg_ga2 = form2["avg_goals_against"]

    # Team 1 expected goals = average of (team1 attack + team2 defense weakness)
    lambda1 = (avg_gf1 + avg_ga2) / 2
    lambda2 = (avg_gf2 + avg_ga1) / 2

    # ── Adjust with standings ──
    if standing1 and standing2:
        total_teams = max(standing1["position"], standing2["position"], 20)
        # Higher-ranked team gets a small boost
        rank_diff = (standing2["position"] - standing1["position"]) / total_teams
        lambda1 += rank_diff * 0.3
        lambda2 -= rank_diff * 0.3

    # ── Adjust with H2H ──
    if h2h and h2h["total_matches"] > 0:
        total_h2h = h2h["total_matches"]
        h2h_factor1 = h2h["team1_wins"] / total_h2h
        h2h_factor2 = h2h["team2_wins"] / total_h2h
        # Small H2H influence
        lambda1 += (h2h_factor1 - h2h_factor2) * 0.2
        lambda2 += (h2h_factor2 - h2h_factor1) * 0.2

    # Ensure lambdas are positive and reasonable
    lambda1 = max(0.3, min(lambda1, 4.0))
    lambda2 = max(0.3, min(lambda2, 4.0))

    # ── Poisson probabilities ──
    score_matrix = poisson_match_probs(lambda1, lambda2)

    # Win / Draw / Loss
    win1 = 0.0
    draw = 0.0
    win2 = 0.0

    score_probs = []
    for i in range(score_matrix.shape[0]):
        for j in range(score_matrix.shape[1]):
            prob = score_matrix[i][j]
            if i > j:
                win1 += prob
            elif i == j:
                draw += prob
            else:
                win2 += prob
            score_probs.append((i, j, prob))

    # Sort scores by probability
    score_probs.sort(key=lambda x: x[2], reverse=True)
    top_scores = []
    for g1, g2, prob in score_probs[:5]:
        if g1 > g2:
            label = f"{team1_name} {g1}-{g2}"
        elif g2 > g1:
            label = f"{team2_name} {g2}-{g1}"
        else:
            label = f"Match nul {g1}-{g2}"
        top_scores.append({"score": f"{g1}-{g2}", "label": label, "prob": prob})

    # Over/Under
    ou = over_under_probs(score_matrix)

    # Confidence level
    confidence = _calculate_confidence(form1, form2, standing1, standing2, h2h, win1, draw, win2)

    return {
        "win1": win1,
        "draw": draw,
        "win2": win2,
        "top_scores": top_scores,
        "over_under": ou,
        "lambda1": lambda1,
        "lambda2": lambda2,
        "confidence": confidence,
    }


def _calculate_confidence(form1, form2, standing1, standing2, h2h, win1, draw, win2):
    """Determine confidence level and reason."""
    max_prob = max(win1, draw, win2)
    reasons = []

    if max_prob > 0.55:
        level = "HAUTE"
        reasons.append("Favori clair selon le modèle")
    elif max_prob > 0.40:
        level = "MOYENNE"
    else:
        level = "BASSE"
        reasons.append("Match très ouvert")

    if standing1 and standing2:
        pos_diff = abs(standing1["position"] - standing2["position"])
        if pos_diff <= 3:
            level = min(level, "MOYENNE", key=lambda x: ["BASSE", "MOYENNE", "HAUTE"].index(x))
            reasons.append("Équipes très proches au classement")
        elif pos_diff >= 10:
            reasons.append("Grand écart au classement")

    if form1["matches_played"] < 3 or form2["matches_played"] < 3:
        level = "BASSE"
        reasons.append("Données insuffisantes")

    if not reasons:
        reasons.append("Analyse basée sur forme et classement")

    return {"level": level, "reason": reasons[0]}
