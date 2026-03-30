def analyze_h2h(h2h_data, team1_id, team2_id):
    """Analyze head-to-head data between two teams.

    Returns dict with team1_wins, team2_wins, draws, recent_matches.
    """
    aggregates = h2h_data.get("aggregates", {})
    total = aggregates.get("numberOfMatches", 0)
    t1_wins = aggregates.get("homeTeam", {}).get("wins", 0)
    t2_wins = aggregates.get("awayTeam", {}).get("wins", 0)
    draws_count = aggregates.get("homeTeam", {}).get("draws", 0)

    # If aggregates aren't structured correctly, try to parse from matches
    if total == 0:
        return _parse_from_matches(h2h_data, team1_id, team2_id)

    return {
        "team1_wins": t1_wins,
        "team2_wins": t2_wins,
        "draws": draws_count,
        "total_matches": total,
    }


def _parse_from_matches(h2h_data, team1_id, team2_id):
    """Fallback: parse H2H from individual match results."""
    matches = h2h_data.get("matches", [])
    t1_wins = t2_wins = draws_count = 0

    for m in matches:
        winner = m.get("score", {}).get("winner")
        home_id = m["homeTeam"]["id"]

        if winner == "DRAW":
            draws_count += 1
        elif winner == "HOME_TEAM":
            if home_id == team1_id:
                t1_wins += 1
            else:
                t2_wins += 1
        elif winner == "AWAY_TEAM":
            if home_id == team1_id:
                t2_wins += 1
            else:
                t1_wins += 1

    return {
        "team1_wins": t1_wins,
        "team2_wins": t2_wins,
        "draws": draws_count,
        "total_matches": len(matches),
    }
