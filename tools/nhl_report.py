import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
SCORES_FILE = ROOT / ".tmp" / "nhl_scores.json"
STANDINGS_FILE = ROOT / ".tmp" / "nhl_standings.json"
OUT = ROOT / ".tmp" / "nhl_report.html"

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0f1117; color: #e8eaf0; line-height: 1.5; }
header { background: #1a1d27; border-bottom: 2px solid #00356b; padding: 20px 32px; }
header h1 { font-size: 1.6rem; color: #fff; letter-spacing: .5px; }
header .meta { color: #8b95a8; font-size: .9rem; margin-top: 4px; }
main { max-width: 1100px; margin: 32px auto; padding: 0 24px; }
h2 { font-size: 1.25rem; color: #c9d0de; margin-bottom: 16px; border-left: 3px solid #0066cc; padding-left: 10px; }
.banner { background: #1e2130; border: 1px solid #3a3f55; border-radius: 8px; padding: 14px 18px; margin-bottom: 24px; color: #a0a8be; font-size: .9rem; }
.banner.warn { border-color: #c47900; color: #f0a500; }
section { margin-bottom: 48px; }

/* Game cards */
.games-grid { display: flex; flex-direction: column; gap: 16px; }
.game-card { background: #1a1d27; border: 1px solid #2a2f42; border-radius: 10px; overflow: hidden; }
.game-card.live { border-color: #1a6e32; }
.game-card.final { border-color: #2a2f42; }
.scoreline { display: flex; align-items: center; justify-content: space-between; padding: 18px 24px; gap: 12px; }
.team { display: flex; align-items: center; gap: 12px; flex: 1; }
.team.home { flex-direction: row-reverse; text-align: right; }
.team img.logo { width: 52px; height: 52px; object-fit: contain; }
.team .abbrev { font-size: 1.4rem; font-weight: 700; color: #fff; }
.team .score { font-size: 2rem; font-weight: 800; color: #fff; min-width: 36px; text-align: center; }
.game-meta { text-align: center; min-width: 100px; }
.status-badge { display: inline-block; font-size: .75rem; font-weight: 700; padding: 4px 10px; border-radius: 12px; letter-spacing: .5px; text-transform: uppercase; }
.status-badge.live { background: #1a6e32; color: #4cff7a; }
.status-badge.final { background: #2a2f42; color: #8b95a8; }
.status-badge.upcoming { background: #1a2540; color: #5b8dd9; }
.status-badge.warmup { background: #2a2535; color: #a87fcc; }
.game-time { font-size: .8rem; color: #6b7490; margin-top: 4px; }
.goals-detail { border-top: 1px solid #22263a; padding: 14px 24px; }
.goals-detail table { width: 100%; border-collapse: collapse; font-size: .85rem; }
.goals-detail th { color: #5b6480; font-weight: 600; text-align: left; padding: 4px 8px; border-bottom: 1px solid #22263a; }
.goals-detail td { padding: 5px 8px; color: #c0c8dc; border-bottom: 1px solid #1a1f30; }
.goals-detail tr:last-child td { border-bottom: none; }
.strength-tag { display: inline-block; font-size: .7rem; font-weight: 700; padding: 1px 5px; border-radius: 4px; background: #1e3055; color: #5b8dd9; margin-left: 4px; }
.strength-tag.sh { background: #3a1a1a; color: #cc5555; }
.no-goals { color: #4a5070; font-size: .85rem; font-style: italic; padding: 4px 0; }

/* Standings table */
.standings-section table { width: 100%; border-collapse: collapse; font-size: .85rem; }
.standings-section th { color: #5b6480; font-weight: 600; text-align: center; padding: 6px 10px; border-bottom: 2px solid #22263a; }
.standings-section th.left { text-align: left; }
.standings-section td { padding: 7px 10px; text-align: center; border-bottom: 1px solid #1a1f30; }
.standings-section td.left { text-align: left; }
.standings-section tr:hover td { background: #1e2235; }
.standings-section .team-cell { display: flex; align-items: center; gap: 8px; }
.standings-section .team-cell img { width: 24px; height: 24px; object-fit: contain; }
.standings-section .div-header td { background: #151820; color: #6b7490; font-size: .75rem; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; border-bottom: 1px solid #22263a; padding: 6px 10px; }
.standings-section .rank-num { color: #5b6480; }

/* View toggle tabs */
.view-tabs { display: flex; gap: 8px; margin-bottom: 20px; }
.view-tab { padding: 8px 20px; border-radius: 6px; border: 1px solid #2a2f42; background: #1a1d27; color: #8b95a8; font-size: .85rem; font-weight: 600; cursor: pointer; transition: background .15s, color .15s; }
.view-tab.active { background: #0066cc; border-color: #0066cc; color: #fff; }
.view-tab:hover:not(.active) { background: #22263a; color: #c9d0de; }
.tab-panel { display: none; }
.tab-panel.active { display: block; }

/* Playoff bracket */
.bracket { display: flex; gap: 24px; overflow-x: auto; padding-bottom: 12px; }
.bracket-round { min-width: 220px; flex-shrink: 0; }
.bracket-round h3 { font-size: .85rem; color: #5b6480; text-transform: uppercase; letter-spacing: .5px; margin-bottom: 12px; }
.series-card { background: #1a1d27; border: 1px solid #2a2f42; border-radius: 8px; padding: 14px; margin-bottom: 12px; }
.series-matchup { display: flex; flex-direction: column; gap: 8px; }
.series-team { display: flex; align-items: center; gap: 8px; }
.series-team img { width: 28px; height: 28px; object-fit: contain; }
.series-team .s-abbrev { font-weight: 700; color: #fff; flex: 1; }
.series-team .s-wins { font-size: 1.1rem; font-weight: 800; color: #fff; }
.series-divider { border: none; border-top: 1px solid #22263a; margin: 4px 0; }
.series-status { font-size: .78rem; color: #6b7490; margin-top: 6px; }

footer { text-align: center; color: #3a3f55; font-size: .78rem; padding: 32px 0 48px; }

/* Goaltender section */
.goalies-detail { border-top: 1px solid #22263a; padding: 10px 24px; }
.goalies-detail table { width: 100%; border-collapse: collapse; font-size: .82rem; }
.goalies-detail th { color: #5b6480; font-weight: 600; text-align: left; padding: 4px 8px; border-bottom: 1px solid #22263a; }
.goalies-detail td { padding: 5px 8px; color: #c0c8dc; border-bottom: 1px solid #1a1f30; }
.goalies-detail tr:last-child td { border-bottom: none; }
"""


def h(s):
    return html.escape(str(s))


def fmt_start_time(utc_str):
    try:
        dt = datetime.fromisoformat(utc_str.replace("Z", "+00:00"))
        return dt.strftime("%H:%M UTC")
    except Exception:
        return utc_str


def render_status(game):
    state = game.get("state", "")
    outcome = game.get("outcome_type", "REG")
    period = game.get("period", 0)
    time_rem = game.get("time_remaining", "")
    intermission = game.get("in_intermission", False)

    if state == "PRE":
        return '<span class="status-badge warmup">Warmup</span>'
    if state == "FUT":
        t = fmt_start_time(game.get("start_time_utc", ""))
        return f'<span class="status-badge upcoming">{h(t)}</span>'
    if state in ("LIVE", "CRIT"):
        if intermission:
            label = f"INT after P{period}"
        else:
            label = f"P{period} {h(time_rem)}" if time_rem else f"P{period}"
        return f'<span class="status-badge live">● {label}</span>'
    # FINAL / OFF
    if outcome == "OT":
        label = "Final/OT"
    elif outcome == "SO":
        label = "Final/SO"
    else:
        label = "Final"
    return f'<span class="status-badge final">{label}</span>'


def render_goalie_section(away_team, home_team):
    rows = ""
    for team in (away_team, home_team):
        abbrev = team.get("abbrev", "")
        for g in team.get("goalies", []):
            if not g.get("toi") or g.get("toi") in ("00:00", "0:00"):
                continue
            name = h(g.get("name", ""))
            toi = h(g.get("toi", "—"))
            saves = g.get("saves")
            shots = g.get("shots_against")
            saves_str = f"{saves}/{shots}" if saves is not None and shots is not None else "—"
            raw_pct = g.get("save_pct")
            pct_str = f".{int(round(raw_pct * 1000)):03d}" if raw_pct is not None else "—"
            rows += f"<tr><td>{name}</td><td>{h(abbrev)}</td><td>{toi}</td><td>{saves_str}</td><td>{pct_str}</td></tr>"
    if not rows:
        return ""
    return f"""
    <div class="goalies-detail">
      <table>
        <thead><tr><th>Goaltender</th><th>Team</th><th>TOI</th><th>SV/SA</th><th>SV%</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>"""


def render_game_card(game):
    away = game["away_team"]
    home = game["home_team"]
    state = game.get("state", "")
    is_live = state in ("LIVE", "CRIT")
    card_class = "live" if is_live else ("final" if state in ("FINAL", "OFF") else "")

    goals_html = ""
    goals = game.get("goals", [])
    if goals:
        rows = ""
        for g in goals:
            first = h(g.get("scorer_first", ""))
            last = h(g.get("scorer_last", ""))
            abbrev = h(g.get("scorer_abbrev", ""))
            period = h(g.get("period", ""))
            ttime = h(g.get("time_in_period", ""))
            strength = g.get("strength", "")
            if strength == "pp":
                stag = '<span class="strength-tag">PP</span>'
            elif strength == "sh":
                stag = '<span class="strength-tag sh">SH</span>'
            else:
                stag = ""
            rows += f"<tr><td>{first[0]}. {last}{stag}</td><td>{abbrev}</td><td>{period}</td><td>{ttime}</td></tr>"
        goals_html = f"""
        <div class="goals-detail">
          <table>
            <thead><tr><th>Scorer</th><th>Team</th><th>Per.</th><th>Time</th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
        </div>"""
    elif not game.get("not_started"):
        goals_html = '<div class="goals-detail"><p class="no-goals">No goals</p></div>'

    away_score = away.get("score", 0)
    home_score = home.get("score", 0)
    goalies_html = render_goalie_section(away, home)

    return f"""
<div class="game-card {card_class}">
  <div class="scoreline">
    <div class="team away">
      <img class="logo" src="{h(away['logo_url'])}" alt="{h(away['abbrev'])}" onerror="this.style.display='none'">
      <span class="abbrev">{h(away['abbrev'])}</span>
      <span class="score">{away_score}</span>
    </div>
    <div class="game-meta">
      {render_status(game)}
    </div>
    <div class="team home">
      <img class="logo" src="{h(home['logo_url'])}" alt="{h(home['abbrev'])}" onerror="this.style.display='none'">
      <span class="abbrev">{h(home['abbrev'])}</span>
      <span class="score">{home_score}</span>
    </div>
  </div>
  {goals_html}
  {goalies_html}
</div>"""


def render_scores_section(scores):
    games = scores.get("games", [])
    game_count = scores.get("game_count", 0)
    date_str = scores.get("game_date", "")
    season_type = scores.get("season_type", "regular")

    banner = ""
    if season_type == "preseason":
        banner = '<div class="banner warn">These are preseason results — standings may not be meaningful.</div>'

    if game_count == 0:
        cards = '<div class="banner">No games scheduled today.</div>'
    else:
        cards = '<div class="games-grid">' + "".join(render_game_card(g) for g in games) + "</div>"

    return f"""
<section>
  <h2>Today's Games — {h(date_str)}</h2>
  {banner}
  {cards}
</section>"""


def render_standings_table(standings):
    if not standings:
        return '<div class="banner">No standings data available.</div>'

    by_division = {}
    for t in standings:
        div = t.get("division", "Unknown")
        conf = t.get("conference", "Unknown")
        key = (conf, div)
        by_division.setdefault(key, []).append(t)

    for key in by_division:
        by_division[key].sort(key=lambda x: (-x.get("points", 0), -x.get("regulation_wins", 0)))

    conf_order = {}
    for t in standings:
        conf = t.get("conference", "")
        div = t.get("division", "")
        if conf not in conf_order:
            conf_order[conf] = set()
        conf_order[conf].add(div)

    rows = ""
    for conf in sorted(conf_order.keys()):
        for div in sorted(conf_order[conf]):
            key = (conf, div)
            rows += f'<tr class="div-header"><td colspan="12">{h(conf)} — {h(div)}</td></tr>'
            for rank, t in enumerate(by_division.get(key, []), 1):
                abbrev = h(t.get("team_abbrev", ""))
                name = h(t.get("team_name", ""))
                logo = h(t.get("logo_url", ""))
                streak = h(t.get("streak", ""))
                diff = t.get("goal_diff", 0)
                diff_str = f"+{diff}" if diff > 0 else str(diff)
                rows += f"""<tr>
                  <td class="rank-num">{rank}</td>
                  <td class="left"><div class="team-cell">
                    <img src="{logo}" alt="{abbrev}" onerror="this.style.display='none'">
                    {name}
                  </div></td>
                  <td>{t.get('games_played', 0)}</td>
                  <td>{t.get('wins', 0)}</td>
                  <td>{t.get('losses', 0)}</td>
                  <td>{t.get('ot_losses', 0)}</td>
                  <td><strong>{t.get('points', 0)}</strong></td>
                  <td>{t.get('goal_for', 0)}</td>
                  <td>{t.get('goal_against', 0)}</td>
                  <td>{diff_str}</td>
                  <td>{streak}</td>
                </tr>"""

    return f"""
<div class="standings-section">
  <table>
    <thead><tr>
      <th class="left">#</th><th class="left">Team</th>
      <th>GP</th><th>W</th><th>L</th><th>OTL</th><th>PTS</th>
      <th>GF</th><th>GA</th><th>DIFF</th><th>STK</th>
    </tr></thead>
    <tbody>{rows}</tbody>
  </table>
</div>"""


def render_bracket(bracket):
    if not bracket or not bracket.get("rounds"):
        return '<div class="banner">Playoff bracket data not available.</div>'

    rounds_html = ""
    for rd in bracket["rounds"]:
        round_name = h(rd.get("round_name", f"Round {rd.get('round_number', '')}"))
        series_html = ""
        for s in rd.get("series", []):
            top = s["team_top"]
            bot = s["team_bottom"]
            status = h(s.get("series_status", ""))
            series_html += f"""
<div class="series-card">
  <div class="series-matchup">
    <div class="series-team">
      <img src="{h(top['logo_url'])}" alt="{h(top['abbrev'])}" onerror="this.style.display='none'">
      <span class="s-abbrev">{h(top['abbrev'])}</span>
      <span class="s-wins">{top['wins']}</span>
    </div>
    <hr class="series-divider">
    <div class="series-team">
      <img src="{h(bot['logo_url'])}" alt="{h(bot['abbrev'])}" onerror="this.style.display='none'">
      <span class="s-abbrev">{h(bot['abbrev'])}</span>
      <span class="s-wins">{bot['wins']}</span>
    </div>
  </div>
  <p class="series-status">{status}</p>
</div>"""
        rounds_html += f'<div class="bracket-round"><h3>{round_name}</h3>{series_html}</div>'

    return f'<div class="bracket">{rounds_html}</div>'


def render_standings_section(standings_data, scores_season_type):
    season_type = standings_data.get("season_type", "regular")
    bracket = standings_data.get("playoff_bracket")
    standings = standings_data.get("standings", [])

    if season_type == "offseason":
        banner = '<div class="banner warn">The season is over — showing final regular season standings.</div>'
        return f"""
<section>
  <h2>Final Standings</h2>
  {banner}
  {render_standings_table(standings)}
</section>"""

    standings_html = render_standings_table(standings)

    if bracket:
        bracket_html = render_bracket(bracket)
        default_tab = "bracket"
        tabs = f"""
<div class="view-tabs">
  <button class="view-tab active" onclick="switchTab('bracket')">Playoff Bracket</button>
  <button class="view-tab" onclick="switchTab('standings')">Standings</button>
</div>
<div id="tab-bracket" class="tab-panel active">{bracket_html}</div>
<div id="tab-standings" class="tab-panel">{standings_html}</div>"""
        title = "Playoffs"
    else:
        tabs = standings_html
        title = "Standings"

    return f"""
<section>
  <h2>{title}</h2>
  {tabs}
</section>"""


def main():
    if not SCORES_FILE.exists():
        print(f"Missing {SCORES_FILE} — run nhl_scores.py first.", file=sys.stderr)
        sys.exit(1)

    scores = json.loads(SCORES_FILE.read_text(encoding="utf-8"))

    standings_data = None
    standings_warning = ""
    if STANDINGS_FILE.exists():
        standings_data = json.loads(STANDINGS_FILE.read_text(encoding="utf-8"))
    else:
        standings_warning = '<div class="banner warn">Standings data not available — run nhl_standings.py.</div>'

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    game_date = scores.get("game_date", "")
    season_type = scores.get("season_type", "regular")

    scores_html = render_scores_section(scores)
    if standings_data:
        standings_html = render_standings_section(standings_data, season_type)
    else:
        standings_html = f"<section><h2>Standings</h2>{standings_warning}</section>"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>NHL Results — {h(game_date)}</title>
  <style>{CSS}</style>
</head>
<body>
  <header>
    <h1>NHL Results</h1>
    <p class="meta">{h(game_date)} &nbsp;·&nbsp; Generated {h(now_utc)}</p>
  </header>
  <main>
    {scores_html}
    {standings_html}
  </main>
  <footer>Data sourced from the NHL public API · Not for commercial use</footer>
  <script>
    function switchTab(name) {{
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.view-tab').forEach(b => b.classList.remove('active'));
      document.getElementById('tab-' + name).classList.add('active');
      event.currentTarget.classList.add('active');
    }}
  </script>
</body>
</html>"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"Report saved to {OUT}")


if __name__ == "__main__":
    main()
