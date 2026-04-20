import json
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).parent.parent / ".tmp" / "nhl_standings.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
LOGO_BASE = "https://assets.nhle.com/logos/nhl/svg/{abbrev}_light.svg"


def fetch(url, retries=1):
    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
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


def get_name(field):
    if isinstance(field, dict):
        return field.get("default", "")
    return str(field) if field else ""


def parse_standings(raw):
    result = []
    for t in raw:
        abbrev = t.get("teamAbbrev", {})
        abbrev = get_name(abbrev) if isinstance(abbrev, dict) else str(abbrev)
        team_name = get_name(t.get("teamName", ""))
        result.append({
            "team_abbrev": abbrev,
            "team_name": team_name,
            "conference": t.get("conferenceName", ""),
            "division": t.get("divisionName", ""),
            "wins": t.get("wins", 0),
            "losses": t.get("losses", 0),
            "ot_losses": t.get("otLosses", 0),
            "points": t.get("points", 0),
            "games_played": t.get("gamesPlayed", 0),
            "goal_for": t.get("goalFor", 0),
            "goal_against": t.get("goalAgainst", 0),
            "goal_diff": t.get("goalDifferential", 0),
            "regulation_wins": t.get("regulationWins", 0),
            "streak": t.get("streakCode", ""),
            "division_rank": t.get("divisionSequence", 0),
            "conference_rank": t.get("conferenceSequence", 0),
            "wildcard_rank": t.get("wildcardSequence", 0),
            "league_rank": t.get("leagueSequence", 0),
            "logo_url": LOGO_BASE.format(abbrev=abbrev),
        })
    return result


def parse_bracket(raw):
    if not raw:
        return None

    # API returns a flat series[] grouped by playoffRound (no rounds[] wrapper)
    flat_series = raw.get("series", [])
    if not flat_series:
        return None

    round_names = {1: "1st Round", 2: "2nd Round", 3: "Conference Finals", 4: "Stanley Cup Final"}
    rounds_map = {}

    for s in flat_series:
        rd_num = s.get("playoffRound", 1)
        top = s.get("topSeedTeam") or {}
        bot = s.get("bottomSeedTeam") or {}
        top_abbrev = top.get("abbrev", "TBD")
        bot_abbrev = bot.get("abbrev", "TBD")
        top_logo = top.get("logo") or (LOGO_BASE.format(abbrev=top_abbrev) if top_abbrev != "TBD" else "")
        bot_logo = bot.get("logo") or (LOGO_BASE.format(abbrev=bot_abbrev) if bot_abbrev != "TBD" else "")
        top_wins = s.get("topSeedWins", 0)
        bot_wins = s.get("bottomSeedWins", 0)

        if top_abbrev == "TBD" and bot_abbrev == "TBD":
            status = "TBD"
        elif top_wins > bot_wins:
            status = f"{top_abbrev} leads {top_wins}-{bot_wins}"
        elif bot_wins > top_wins:
            status = f"{bot_abbrev} leads {bot_wins}-{top_wins}"
        else:
            status = f"Tied {top_wins}-{bot_wins}" if top_wins > 0 else "Not started"

        entry = {
            "series_letter": s.get("seriesLetter", ""),
            "team_top": {"abbrev": top_abbrev, "wins": top_wins, "logo_url": top_logo},
            "team_bottom": {"abbrev": bot_abbrev, "wins": bot_wins, "logo_url": bot_logo},
            "series_status": status,
        }
        rounds_map.setdefault(rd_num, []).append(entry)

    rounds = [
        {
            "round_number": rd_num,
            "round_name": round_names.get(rd_num, f"Round {rd_num}"),
            "series": series_list,
        }
        for rd_num, series_list in sorted(rounds_map.items())
    ]
    return {"rounds": rounds} if rounds else None


def current_season_year():
    now = datetime.now(timezone.utc)
    return now.year + 1 if now.month >= 9 else now.year


def main():
    standings_data = fetch("https://api-web.nhle.com/v1/standings/now", retries=1)
    if standings_data is None:
        print("Failed to fetch standings from NHL API.", file=sys.stderr)
        sys.exit(1)

    standings = parse_standings(standings_data.get("standings", []))

    year = current_season_year()
    bracket_data = fetch(f"https://api-web.nhle.com/v1/playoff-bracket/{year}")
    bracket = parse_bracket(bracket_data)

    if bracket:
        season_type = "playoffs"
    elif standings_data is None or not standings:
        season_type = "offseason"
    else:
        season_type = "regular"

    output = {
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "season": f"{year}{year + 1}",
        "season_type": season_type,
        "standings": standings,
        "playoff_bracket": bracket,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved standings ({len(standings)} teams, season_type={season_type}) to {OUT}")


if __name__ == "__main__":
    main()
