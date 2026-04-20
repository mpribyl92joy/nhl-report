import json
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).parent.parent / ".tmp" / "nhl_scores.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
LOGO_BASE = "https://assets.nhle.com/logos/nhl/svg/{abbrev}_light.svg"
SEASON_TYPES = {1: "preseason", 2: "regular", 3: "playoffs"}


def fetch(url, retries=1):
    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            print(f"HTTP {e.code} for {url}", file=sys.stderr)
            if attempt < retries:
                time.sleep(3)
            else:
                return None
        except Exception as e:
            print(f"Error fetching {url}: {e}", file=sys.stderr)
            if attempt < retries:
                time.sleep(3)
            else:
                return None


def period_label(p):
    if isinstance(p, int):
        if p <= 3:
            return str(p)
        return "OT"
    return str(p)


def parse_goal(g):
    strength = (g.get("strength") or "ev").lower()
    period_raw = g.get("period", 0)
    period_type = g.get("periodType", "")
    if period_type == "OT" or (isinstance(period_raw, int) and period_raw > 3):
        period_disp = "OT"
    elif period_type == "SO":
        period_disp = "SO"
    else:
        period_disp = period_label(period_raw)

    return {
        "scorer_first": g.get("firstName", {}).get("default", g.get("firstName", "")),
        "scorer_last": g.get("lastName", {}).get("default", g.get("lastName", "")),
        "scorer_abbrev": g.get("teamAbbrev", "") if isinstance(g.get("teamAbbrev"), str) else g.get("teamAbbrev", {}).get("default", ""),
        "period": period_disp,
        "time_in_period": g.get("timeInPeriod", ""),
        "strength": strength if strength != "ev" else "",
        "goals_to_date": g.get("goalsToDate", None),
    }


def fetch_goalie_stats(game_id):
    data = fetch(f"https://api-web.nhle.com/v1/gamecenter/{game_id}/boxscore")
    if not data:
        return [], []

    player_stats = data.get("playerByGameStats", {})

    def parse_goalies(team_stats):
        goalies = []
        for g in team_stats.get("goalies", []):
            name = g.get("name", {})
            name_str = name.get("default", "") if isinstance(name, dict) else str(name)
            toi = g.get("toi", "")

            # saves/shotsAgainst may come as separate ints or a combined "saves/shots" string
            saves_against = g.get("saveShotsAgainst", "")
            saves = g.get("saves", None)
            shots_against = g.get("shotsAgainst", None)
            if saves_against and "/" in str(saves_against):
                parts = str(saves_against).split("/")
                try:
                    saves = int(parts[0])
                    shots_against = int(parts[1])
                except ValueError:
                    pass

            raw_pct = g.get("savePercentage", None)
            if raw_pct is None and saves is not None and shots_against:
                raw_pct = saves / shots_against

            goalies.append({
                "name": name_str,
                "toi": toi,
                "saves": saves,
                "shots_against": shots_against,
                "save_pct": raw_pct,
            })
        return goalies

    return (
        parse_goalies(player_stats.get("awayTeam", {})),
        parse_goalies(player_stats.get("homeTeam", {})),
    )


def fetch_live_goals(game_id):
    data = fetch(f"https://api-web.nhle.com/v1/gamecenter/{game_id}/play-by-play")
    if not data:
        return None

    players = {p["playerId"]: p for p in data.get("rosterSpots", [])}
    goals = []
    for play in data.get("plays", []):
        if play.get("typeDescKey") != "goal":
            continue
        details = play.get("details", {})
        pd = play.get("periodDescriptor", {})
        period_num = pd.get("number", 0)
        period_type = pd.get("periodType", "REG")

        if period_type == "OT":
            period_disp = "OT"
        elif period_type == "SO":
            period_disp = "SO"
        else:
            period_disp = str(period_num)

        scorer_id = details.get("scoringPlayerId")
        scorer = players.get(scorer_id, {})
        first = scorer.get("firstName", {})
        last = scorer.get("lastName", {})
        first_name = first.get("default", "") if isinstance(first, dict) else str(first)
        last_name = last.get("default", "") if isinstance(last, dict) else str(last)

        abbrev_raw = details.get("scoringPlayerAbbrev", "")
        if not abbrev_raw:
            home_score = details.get("homeScore", 0)
            away_score = details.get("awayScore", 0)
            abbrev_raw = ""

        goals.append({
            "scorer_first": first_name,
            "scorer_last": last_name,
            "scorer_abbrev": abbrev_raw,
            "period": period_disp,
            "time_in_period": play.get("timeInPeriod", ""),
            "strength": "",
            "goals_to_date": None,
        })
    return goals


def main():
    data = fetch("https://api-web.nhle.com/v1/score/now", retries=1)
    if data is None:
        print("Failed to fetch scores from NHL API.", file=sys.stderr)
        sys.exit(1)

    raw_games = data.get("games", [])
    game_date = data.get("gameDate", datetime.now(timezone.utc).strftime("%Y-%m-%d"))

    games = []
    overall_season_type = "regular"

    for g in raw_games:
        game_type = g.get("gameType", 2)
        season_type = SEASON_TYPES.get(game_type, "regular")
        if game_type == 3:
            overall_season_type = "playoffs"
        elif game_type == 1:
            overall_season_type = "preseason"

        state = g.get("gameState", "")
        away = g.get("awayTeam", {})
        home = g.get("homeTeam", {})
        away_abbrev = away.get("abbrev", "")
        home_abbrev = home.get("abbrev", "")

        outcome = g.get("gameOutcome", {})
        outcome_type = outcome.get("lastPeriodType", "REG") if outcome else "REG"

        clock = g.get("clock", {})
        time_remaining = clock.get("timeRemaining", "") if clock else ""
        in_intermission = clock.get("inIntermission", False) if clock else False

        raw_goals = g.get("goals", [])
        is_live = state in ("LIVE", "CRIT")
        not_started = state == "FUT"

        game_id = g.get("id", g.get("gameId"))

        if is_live and len(raw_goals) == 0:
            live_goals = fetch_live_goals(game_id)
            goals = live_goals if live_goals is not None else []
        else:
            goals = [parse_goal(goal) for goal in raw_goals]

        away_goalies, home_goalies = [], []
        if not not_started:
            away_goalies, home_goalies = fetch_goalie_stats(game_id)

        games.append({
            "game_id": game_id,
            "season_type": season_type,
            "state": state,
            "not_started": not_started,
            "in_progress": is_live,
            "outcome_type": outcome_type,
            "start_time_utc": g.get("startTimeUTC", ""),
            "period": g.get("period", 0),
            "time_remaining": time_remaining,
            "in_intermission": in_intermission,
            "away_team": {
                "abbrev": away_abbrev,
                "score": away.get("score", 0),
                "logo_url": LOGO_BASE.format(abbrev=away_abbrev),
                "goalies": away_goalies,
            },
            "home_team": {
                "abbrev": home_abbrev,
                "score": home.get("score", 0),
                "logo_url": LOGO_BASE.format(abbrev=home_abbrev),
                "goalies": home_goalies,
            },
            "goals": goals,
        })

    output = {
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "game_date": game_date,
        "season_type": overall_season_type,
        "game_count": len(games),
        "games": games,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(games)} game(s) to {OUT}")


if __name__ == "__main__":
    main()
