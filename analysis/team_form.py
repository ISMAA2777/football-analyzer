def analyze_form(matches, team_id):
    """Analyze recent form for a team from its last matches.

    Returns dict with wins, draws, losses, goals_for, goals_against, form_string, points.
    """
    wins = draws = losses = goals_for = goals_against = 0
    form = []

    for m in matches:
        score = m.get("score", {})
        ft = score.get("fullTime", {})
        home_goals = ft.get("home")
        away_goals = ft.get("away")

        if home_goals is None or away_goals is None:
            continue

        home_id = m["homeTeam"]["id"]
        is_home = home_id == team_id

        if is_home:
            gf, ga = home_goals, away_goals
        else:
            gf, ga = away_goals, home_goals

        goals_for += gf
        goals_against += ga

        if gf > ga:
            wins += 1
            form.append("V")
        elif gf == ga:
            draws += 1
            form.append("N")
        else:
            losses += 1
            form.append("D")

    total = wins + draws + losses
    return {
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "form_string": " ".join(form),
        "points": wins * 3 + draws,
        "matches_played": total,
        "avg_goals_for": goals_for / total if total else 0,
        "avg_goals_against": goals_against / total if total else 0,
    }
