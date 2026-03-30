from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


def print_report(team1_name, team2_name, match_info, predictions, form1, form2,
                 standing1, standing2, h2h, scorers1, scorers2):
    """Print the full analysis report with rich formatting."""
    date_str = match_info.get("utcDate", "Date inconnue")[:10] if match_info else "N/A"
    competition = ""
    if match_info:
        competition = match_info.get("competition", {}).get("name", "")

    header = f"⚽ ANALYSE : {team1_name} vs {team2_name}"
    if competition:
        header += f"\n{competition} - {date_str}"

    console.print()
    console.print(Panel(header, style="bold cyan", width=60))

    # ── Result probabilities ──
    _print_result_probs(team1_name, team2_name, predictions)

    # ── Exact scores ──
    _print_exact_scores(predictions)

    # ── Over/Under ──
    _print_over_under(predictions)

    # ── Recent form ──
    _print_form(team1_name, team2_name, form1, form2)

    # ── Standings ──
    _print_standings(team1_name, team2_name, standing1, standing2)

    # ── Head to head ──
    _print_h2h(team1_name, team2_name, h2h)

    # ── Top scorers ──
    _print_scorers(team1_name, team2_name, scorers1, scorers2)

    # ── Confidence ──
    _print_confidence(predictions)

    console.print("═" * 60, style="cyan")
    console.print()


def _print_result_probs(team1, team2, preds):
    console.print("\n[bold yellow]📊 RÉSULTAT PROBABLE[/bold yellow]")
    w1 = preds["win1"] * 100
    d = preds["draw"] * 100
    w2 = preds["win2"] * 100

    # Highlight the most likely outcome
    items = [
        (f"  {team1} gagne", w1),
        ("  Match nul", d),
        (f"  {team2} gagne", w2),
    ]
    max_prob = max(w1, d, w2)
    for label, prob in items:
        style = "bold green" if prob == max_prob else ""
        bar = "█" * int(prob / 2)
        console.print(f"  {label:<25s}: [bold]{prob:5.1f}%[/bold] {bar}", style=style)


def _print_exact_scores(preds):
    console.print("\n[bold yellow]🎯 SCORES EXACTS (Top 5)[/bold yellow]")
    for s in preds["top_scores"]:
        bar = "█" * int(s["prob"] * 100 / 2)
        console.print(f"  {s['label']:<25s}: {s['prob']*100:5.1f}%  {bar}")


def _print_over_under(preds):
    console.print("\n[bold yellow]📈 OVER/UNDER[/bold yellow]")
    for threshold, prob in sorted(preds["over_under"].items()):
        bar = "█" * int(prob * 100 / 2)
        console.print(f"  +{threshold} buts : {prob*100:5.1f}%  {bar}")


def _print_form(team1, team2, form1, form2):
    console.print("\n[bold yellow]📋 FORME RÉCENTE (5 matchs)[/bold yellow]")

    def _color_form(form_str):
        result = Text()
        for ch in form_str.split():
            if ch == "V":
                result.append(ch, style="bold green")
            elif ch == "N":
                result.append(ch, style="bold yellow")
            elif ch == "D":
                result.append(ch, style="bold red")
            result.append(" ")
        return result

    line1 = Text(f"  {team1:<20s}: ")
    line1.append_text(_color_form(form1["form_string"]))
    line1.append(f"({form1['points']} pts)")
    console.print(line1)

    line2 = Text(f"  {team2:<20s}: ")
    line2.append_text(_color_form(form2["form_string"]))
    line2.append(f"({form2['points']} pts)")
    console.print(line2)


def _print_standings(team1, team2, standing1, standing2):
    if not standing1 or not standing2:
        return
    console.print("\n[bold yellow]🏆 CLASSEMENT[/bold yellow]")
    console.print(f"  {team1:<20s}: {standing1['position']}{'ème' if standing1['position'] > 1 else 'er'} ({standing1['points']} pts)")
    console.print(f"  {team2:<20s}: {standing2['position']}{'ème' if standing2['position'] > 1 else 'er'} ({standing2['points']} pts)")


def _print_h2h(team1, team2, h2h):
    if not h2h or h2h["total_matches"] == 0:
        console.print("\n[bold yellow]⚔️  CONFRONTATIONS DIRECTES[/bold yellow]")
        console.print("  Pas de données disponibles")
        return
    console.print(f"\n[bold yellow]⚔️  CONFRONTATIONS DIRECTES ({h2h['total_matches']} dernières)[/bold yellow]")
    console.print(f"  {team1:<20s}: {h2h['team1_wins']} victoires")
    console.print(f"  {team2:<20s}: {h2h['team2_wins']} victoires")
    console.print(f"  {'Nuls':<20s}: {h2h['draws']}")


def _print_scorers(team1, team2, scorers1, scorers2):
    if not scorers1 and not scorers2:
        return
    console.print("\n[bold yellow]👟 BUTEURS PROBABLES[/bold yellow]")
    for name, team_name, goals in scorers1[:3]:
        console.print(f"  {name} ({team_name}) - {goals} buts cette saison")
    for name, team_name, goals in scorers2[:3]:
        console.print(f"  {name} ({team_name}) - {goals} buts cette saison")


def _print_confidence(preds):
    conf = preds["confidence"]
    level = conf["level"]
    if level == "HAUTE":
        style = "bold green"
    elif level == "MOYENNE":
        style = "bold yellow"
    else:
        style = "bold red"
    console.print(f"\n[bold yellow]💡 CONFIANCE[/bold yellow] : [{style}]{level}[/{style}]")
    console.print(f"  Raison : {conf['reason']}")
    console.print()


def print_match_list(matches, league_name):
    """Print a list of upcoming matches."""
    console.print(Panel(f"📅 Prochains matchs - {league_name}", style="bold cyan", width=60))
    if not matches:
        console.print("  Aucun match programmé")
        return

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Date", width=12)
    table.add_column("Domicile", width=20)
    table.add_column("", width=3, justify="center")
    table.add_column("Extérieur", width=20)

    for m in matches[:15]:
        date = m.get("utcDate", "")[:10]
        home = m["homeTeam"]["name"]
        away = m["awayTeam"]["name"]
        table.add_row(date, home, "vs", away)

    console.print(table)


def print_next_match(team_name, match):
    """Print info about a team's next match."""
    if not match:
        console.print(f"  Aucun match programmé pour {team_name}")
        return
    date = match.get("utcDate", "")[:10]
    home = match["homeTeam"]["name"]
    away = match["awayTeam"]["name"]
    comp = match.get("competition", {}).get("name", "")
    console.print(Panel(
        f"⚽ Prochain match de {team_name}\n{home} vs {away}\n{comp} - {date}",
        style="bold cyan", width=60
    ))
