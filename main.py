#!/usr/bin/env python3
"""Football Betting Analysis Bot - CLI entry point."""

import argparse
import sys
import re

from rich.console import Console

from api.football_data import FootballDataAPI
from analysis.team_form import analyze_form
from analysis.head_to_head import analyze_h2h
from analysis.standings import get_team_standing
from analysis.predictions import calculate_predictions
from output.report import print_report, print_match_list, print_next_match

console = Console()


def parse_match_input(text):
    """Parse 'Team1 vs Team2' input."""
    patterns = [r"(.+?)\s+vs\.?\s+(.+)", r"(.+?)\s+-\s+(.+)"]
    for p in patterns:
        match = re.match(p, text.strip(), re.IGNORECASE)
        if match:
            return match.group(1).strip(), match.group(2).strip()
    return None, None


def analyze_match(api, team1_name, team2_name):
    """Run full analysis for a match between two teams."""
    console.print(f"\n🔍 Recherche : {team1_name} vs {team2_name}...\n")

    # Search teams
    team1, league1 = api.search_team(team1_name)
    if not team1:
        suggestions = api.suggest_teams(team1_name)
        console.print(f"[red]❌ Équipe '{team1_name}' non trouvée.[/red]")
        if suggestions:
            console.print(f"  Suggestions : {', '.join(suggestions)}")
        return

    team2, league2 = api.search_team(team2_name)
    if not team2:
        suggestions = api.suggest_teams(team2_name)
        console.print(f"[red]❌ Équipe '{team2_name}' non trouvée.[/red]")
        if suggestions:
            console.print(f"  Suggestions : {', '.join(suggestions)}")
        return

    t1_id = team1["id"]
    t2_id = team2["id"]
    t1_name = team1["name"]
    t2_name = team2["name"]
    league_code = league1  # Use first team's league

    console.print(f"  ✅ {t1_name} (ID: {t1_id})")
    console.print(f"  ✅ {t2_name} (ID: {t2_id})")

    # Find next match
    console.print("  📅 Recherche du prochain match...")
    match_info = api.find_next_match(t1_id, t2_id)
    if not match_info:
        console.print("  ⚠️  Aucun match prévu. Recherche du dernier résultat...")
        match_info = api.find_last_match(t1_id, t2_id)
        if match_info:
            console.print(f"  Dernier match trouvé : {match_info.get('utcDate', '')[:10]}")

    # Get recent form
    console.print("  📊 Analyse de la forme récente...")
    finished1 = api.get_finished_matches(t1_id, limit=5)
    finished2 = api.get_finished_matches(t2_id, limit=5)
    form1 = analyze_form(finished1, t1_id)
    form2 = analyze_form(finished2, t2_id)

    # Get standings
    console.print("  🏆 Récupération du classement...")
    standing1 = standing2 = None
    try:
        table = api.get_standings(league_code)
        standing1 = get_team_standing(table, t1_id)
        standing2 = get_team_standing(table, t2_id)
        # If team2 isn't in same league standings, try its own league
        if not standing2 and league2 != league1:
            table2 = api.get_standings(league2)
            standing2 = get_team_standing(table2, t2_id)
    except Exception:
        pass

    # Head to head
    console.print("  ⚔️  Confrontations directes...")
    h2h = {"team1_wins": 0, "team2_wins": 0, "draws": 0, "total_matches": 0}
    if match_info:
        try:
            h2h_raw, _ = api.get_head_to_head(match_info["id"])
            h2h = analyze_h2h(h2h_raw, t1_id, t2_id)
        except Exception:
            pass

    # Get top scorers for probable goalscorers
    console.print("  👟 Buteurs probables...")
    scorers1 = []
    scorers2 = []
    try:
        all_scorers = api.get_scorers(league_code, limit=30)
        for s in all_scorers:
            player_name = s["player"]["name"]
            team_name = s["team"]["name"]
            goals = s.get("goals", 0) or s.get("numberOfGoals", 0)
            if s["team"]["id"] == t1_id:
                scorers1.append((player_name, team_name, goals))
            elif s["team"]["id"] == t2_id:
                scorers2.append((player_name, team_name, goals))
    except Exception:
        pass

    # Calculate predictions
    console.print("  🧮 Calcul des probabilités...\n")
    predictions = calculate_predictions(form1, form2, standing1, standing2, h2h, t1_name, t2_name)

    # Print report
    print_report(t1_name, t2_name, match_info, predictions, form1, form2,
                 standing1, standing2, h2h, scorers1, scorers2)


def list_matches(api, league_code):
    """List upcoming matches for a league."""
    from config import LEAGUES
    league_name = LEAGUES.get(league_code, league_code)
    console.print(f"\n🔍 Chargement des matchs de {league_name}...\n")
    try:
        matches = api.get_upcoming_league_matches(league_code)
        print_match_list(matches, league_name)
    except Exception as e:
        console.print(f"[red]❌ Erreur : {e}[/red]")


def show_team_next(api, team_name):
    """Show next match for a specific team."""
    team, league = api.search_team(team_name)
    if not team:
        suggestions = api.suggest_teams(team_name)
        console.print(f"[red]❌ Équipe '{team_name}' non trouvée.[/red]")
        if suggestions:
            console.print(f"  Suggestions : {', '.join(suggestions)}")
        return

    matches = api.get_scheduled_matches(team["id"], limit=1)
    if matches:
        print_next_match(team["name"], matches[0])
    else:
        console.print(f"  Aucun match programmé pour {team['name']}")
        # Show last result instead
        last = api.get_finished_matches(team["id"], limit=1)
        if last:
            m = last[0]
            ft = m["score"]["fullTime"]
            console.print(f"  Dernier résultat : {m['homeTeam']['name']} {ft['home']}-{ft['away']} {m['awayTeam']['name']}")


def main():
    parser = argparse.ArgumentParser(
        description="⚽ Football Betting Analysis Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  python main.py "Liverpool vs Arsenal"
  python main.py --league PL --list
  python main.py --team "PSG"
  python main.py --test
        """,
    )
    parser.add_argument("match", nargs="?", help='Match à analyser (ex: "Liverpool vs Arsenal")')
    parser.add_argument("--league", "-l", help="Code de la ligue (PL, BL1, SA, PD, FL1, CL)")
    parser.add_argument("--list", action="store_true", help="Lister les prochains matchs de la ligue")
    parser.add_argument("--team", "-t", help="Prochain match d'une équipe")
    parser.add_argument("--test", action="store_true", help="Tester la connexion API")

    args = parser.parse_args()
    api = FootballDataAPI()

    if args.test:
        api.test_connection()
        return

    if args.list:
        league = args.league or "PL"
        list_matches(api, league)
        return

    if args.team:
        show_team_next(api, args.team)
        return

    if args.match:
        team1, team2 = parse_match_input(args.match)
        if not team1 or not team2:
            console.print("[red]❌ Format invalide. Utilisez : \"Équipe1 vs Équipe2\"[/red]")
            sys.exit(1)
        analyze_match(api, team1, team2)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
