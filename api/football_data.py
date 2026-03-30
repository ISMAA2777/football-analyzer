import requests
from difflib import get_close_matches
from config import BASE_URL, HEADERS, LEAGUES


class FootballDataAPI:
    """Client for Football-Data.org API v4."""

    def __init__(self):
        self.base_url = BASE_URL
        self.headers = HEADERS
        self._teams_cache = {}

    def _get(self, endpoint, params=None):
        url = f"{self.base_url}{endpoint}"
        resp = requests.get(url, headers=self.headers, params=params, timeout=15)
        if resp.status_code == 429:
            raise Exception("Limite API atteinte. Attendez quelques secondes avant de réessayer.")
        if resp.status_code == 403:
            raise Exception("Accès refusé. Vérifiez votre clé API.")
        resp.raise_for_status()
        return resp.json()

    # ── Teams ──────────────────────────────────────────────────────────

    def get_teams_for_league(self, league_code):
        data = self._get(f"/competitions/{league_code}/teams")
        return data.get("teams", [])

    def search_team(self, name):
        """Search for a team by name across all free leagues. Returns (team, league_code)."""
        name_lower = name.lower().strip()
        all_names = {}

        for code in LEAGUES:
            if code in self._teams_cache:
                teams = self._teams_cache[code]
            else:
                try:
                    teams = self.get_teams_for_league(code)
                    self._teams_cache[code] = teams
                except Exception:
                    continue

            for team in teams:
                for field in (team["name"], team.get("shortName", ""), team.get("tla", "")):
                    if field and field.lower() == name_lower:
                        return team, code
                    all_names[field.lower()] = (team, code)

        # Fuzzy match
        close = get_close_matches(name_lower, list(all_names.keys()), n=5, cutoff=0.4)
        if close:
            # Return best match
            return all_names[close[0]][0], all_names[close[0]][1]

        return None, None

    def suggest_teams(self, name):
        """Return a list of similar team names for suggestions."""
        name_lower = name.lower().strip()
        all_names = {}

        for code in LEAGUES:
            if code in self._teams_cache:
                teams = self._teams_cache[code]
            else:
                try:
                    teams = self.get_teams_for_league(code)
                    self._teams_cache[code] = teams
                except Exception:
                    continue
            for team in teams:
                all_names[team["name"].lower()] = team["name"]

        close = get_close_matches(name_lower, list(all_names.keys()), n=5, cutoff=0.3)
        return [all_names[c] for c in close]

    # ── Matches ────────────────────────────────────────────────────────

    def get_team_matches(self, team_id, status="FINISHED", limit=5):
        params = {"status": status, "limit": limit}
        data = self._get(f"/teams/{team_id}/matches", params=params)
        return data.get("matches", [])

    def get_scheduled_matches(self, team_id, limit=5):
        return self.get_team_matches(team_id, status="SCHEDULED", limit=limit)

    def get_finished_matches(self, team_id, limit=5):
        return self.get_team_matches(team_id, status="FINISHED", limit=limit)

    def get_head_to_head(self, match_id):
        data = self._get(f"/matches/{match_id}")
        return data.get("head2head", {}), data

    def get_match_details(self, match_id):
        return self._get(f"/matches/{match_id}")

    # ── Competitions ───────────────────────────────────────────────────

    def get_standings(self, league_code):
        data = self._get(f"/competitions/{league_code}/standings")
        standings = data.get("standings", [])
        for s in standings:
            if s.get("type") == "TOTAL":
                return s.get("table", [])
        return standings[0].get("table", []) if standings else []

    def get_scorers(self, league_code, limit=20):
        data = self._get(f"/competitions/{league_code}/scorers", params={"limit": limit})
        return data.get("scorers", [])

    def get_upcoming_league_matches(self, league_code, matchday=None):
        params = {"status": "SCHEDULED"}
        if matchday:
            params["matchday"] = matchday
        data = self._get(f"/competitions/{league_code}/matches", params=params)
        return data.get("matches", [])

    # ── Find match between two teams ───────────────────────────────────

    def find_next_match(self, team1_id, team2_id):
        """Find the next scheduled match between two teams."""
        matches = self.get_scheduled_matches(team1_id, limit=15)
        for m in matches:
            home_id = m["homeTeam"]["id"]
            away_id = m["awayTeam"]["id"]
            if {home_id, away_id} == {team1_id, team2_id}:
                return m
        return None

    def find_last_match(self, team1_id, team2_id):
        """Find the most recent finished match between two teams."""
        matches = self.get_finished_matches(team1_id, limit=20)
        for m in matches:
            home_id = m["homeTeam"]["id"]
            away_id = m["awayTeam"]["id"]
            if {home_id, away_id} == {team1_id, team2_id}:
                return m
        return None

    # ── Connection test ────────────────────────────────────────────────

    def test_connection(self):
        try:
            data = self._get("/competitions/PL")
            name = data.get("name", "Unknown")
            print(f"✅ Connexion réussie ! Compétition : {name}")
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion : {e}")
            return False
