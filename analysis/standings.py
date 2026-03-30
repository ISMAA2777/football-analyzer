def get_team_standing(table, team_id):
    """Find a team's position in the standings table.

    Returns dict with position, points, played, won, draw, lost, goalsFor, goalsAgainst, goalDifference.
    """
    for row in table:
        if row["team"]["id"] == team_id:
            return {
                "position": row["position"],
                "points": row["points"],
                "played": row["playedGames"],
                "won": row["won"],
                "draw": row["draw"],
                "lost": row["lost"],
                "goals_for": row["goalsFor"],
                "goals_against": row["goalsAgainst"],
                "goal_difference": row["goalDifference"],
            }
    return None
