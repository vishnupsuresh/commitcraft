"""
Implementation of the intramural standings specification.
"""
from datetime import date

class InvalidInputError(Exception):
    """Raised for any invalid input (as per section 6 of spec)"""


def standings(results, as_of):
    """
    Calculates league standings based on a list of match records.

    Args:
        results: A list of match record dictionaries.
        as_of: An ISO formatted date string (YYYY-MM-DD).

    Returns:
        A list of per-team records (dictionaries).

    Raises:
        InvalidInputError: If any input is malformed or invalid.
    """
    if not isinstance(results, list):
        raise InvalidInputError("results must be a list")

    try:
        as_of_date = date.fromisoformat(as_of)
    except (ValueError, TypeError):
        raise InvalidInputError("Invalid --as-of date")

    parsed_matches = []
    teams_who_played_before_or_on_as_of = set()

    for match in results:
        if not isinstance(match, dict):
            raise InvalidInputError("match record must be a dictionary")
        
        for key in ["date", "home", "away"]:
            if key not in match:
                raise InvalidInputError(f"Missing required key: {key}")
        
        try:
            match_date = date.fromisoformat(match["date"])
        except (ValueError, TypeError):
            raise InvalidInputError("Malformed date in match record")

        h = match["home"]
        a = match["away"]
        if not isinstance(h, str) or not isinstance(a, str):
            raise InvalidInputError("Team names must be strings")
        
        h_stripped = h.strip()
        a_stripped = a.strip()
        if not h_stripped or not a_stripped:
            raise InvalidInputError("Team names cannot be empty or whitespace-only")
        if h_stripped == a_stripped:
            raise InvalidInputError("A team cannot play itself")
            
        forfeit_by = match.get("forfeit_by")
        if forfeit_by is not None and forfeit_by not in ["home", "away"]:
            raise InvalidInputError("Invalid forfeit_by value")
        
        if "home_goals" in match and isinstance(match["home_goals"], int) and match["home_goals"] < 0:
            raise InvalidInputError("Goals cannot be negative")
        if "away_goals" in match and isinstance(match["away_goals"], int) and match["away_goals"] < 0:
            raise InvalidInputError("Goals cannot be negative")

        if forfeit_by is None:
            if "home_goals" not in match or "away_goals" not in match:
                raise InvalidInputError("Missing goal counts in a non-forfeit match")
            if not isinstance(match["home_goals"], int) or not isinstance(match["away_goals"], int):
                raise InvalidInputError("Goals must be integers")

        if match_date <= as_of_date:
            parsed_matches.append({
                "date": match_date,
                "home": h_stripped,
                "away": a_stripped,
                "home_goals": match.get("home_goals"),
                "away_goals": match.get("away_goals"),
                "forfeit_by": forfeit_by
            })
            teams_who_played_before_or_on_as_of.add(h_stripped)
            teams_who_played_before_or_on_as_of.add(a_stripped)

    all_teams = sorted(list(teams_who_played_before_or_on_as_of))
    
    stats = {t: {
        "played": 0, "wins": 0, "draws": 0, "losses": 0,
        "goals_for": 0, "goals_against": 0, "points": 0, "forfeits": 0
    } for t in all_teams}

    for m in parsed_matches:
        h, a = m["home"], m["away"]
        f = m["forfeit_by"]
        if f == "home":
            stats[h]["played"] += 1
            stats[h]["losses"] += 1
            stats[h]["forfeits"] += 1
            stats[a]["played"] += 1
            stats[a]["wins"] += 1
            stats[a]["points"] += 3
        elif f == "away":
            stats[a]["played"] += 1
            stats[a]["losses"] += 1
            stats[a]["forfeits"] += 1
            stats[h]["played"] += 1
            stats[h]["wins"] += 1
            stats[h]["points"] += 3
        else:
            hg, ag = m["home_goals"], m["away_goals"]
            stats[h]["played"] += 1
            stats[a]["played"] += 1
            stats[h]["goals_for"] += hg
            stats[h]["goals_against"] += ag
            stats[a]["goals_for"] += ag
            stats[a]["goals_against"] += hg
            if hg > ag:
                stats[h]["wins"] += 1
                stats[h]["points"] += 3
                stats[a]["losses"] += 1
            elif ag > hg:
                stats[a]["wins"] += 1
                stats[a]["points"] += 3
                stats[h]["losses"] += 1
            else:
                stats[h]["draws"] += 1
                stats[h]["points"] += 1
                stats[a]["draws"] += 1
                stats[a]["points"] += 1

    def get_h2h_points(team, group_set):
        pts = 0
        for m in parsed_matches:
            mh, ma = m["home"], m["away"]
            if mh in group_set and ma in group_set:
                if mh == team or ma == team:
                    if m["forfeit_by"] is None:
                        hg, ag = m["home_goals"], m["away_goals"]
                        if mh == team:
                            if hg > ag: pts += 3
                            elif hg < ag: pts += 0
                            else: pts += 1
                        else:
                            if ag > hg: pts += 3
                            elif ag < hg: pts += 0
                            else: pts += 1
                    else:
                        f = m["forfeit_by"]
                        if f == "home":
                            if mh == team: pts += 0
                            else: pts += 3
                        else:
                            if ma == team: pts += 0
                            else: pts += 3
        return pts

    points_groups = {}
    for t in all_teams:
        p = stats[t]["points"]
        if p not in points_groups:
            points_groups[p] = []
        points_groups[p].append(t)
    
    for p in points_groups:
        group = points_groups[p]
        if len(group) > 1:
            group_set = set(group)
            group.sort(key=lambda t: (
                get_h2h_points(t, group_set),
                stats[t]["goals_for"] - stats[t]["goals_against"],
                stats[t]["goals_for"],
                -stats[t]["forfeits"]
            ), reverse=True)
        else:
            group.sort(key=lambda t: (
                stats[t]["forfeits"],
                -stats[t]["goals_for"],
                -(stats[t]["goals_for"] - stats[t]["goals_against"])
            ))
            
    final_sorted = []
    for p in sorted(points_groups.keys(), reverse=True):
        final_sorted.extend(points_groups[p])
        
    result_table = []
    current_pos = 1
    for idx, t in enumerate(final_sorted):
        if idx > 0:
            prev_t = final_sorted[idx-1]
            def are_tied(t1, t2):
                if stats[t1]["points"] != stats[t2]["points"]: return False
                group_set = {st for st in all_teams if stats[st]["points"] == stats[t1]["points"]}
                if get_h2h_points(t1, group_set) != get_h2h_points(t2, group_set): return False
                if (stats[t1]["goals_for"] - stats[t1]["goals_against"]) != (stats[t2]["goals_for"] - stats[t2]["goals_against"]): return False
                if stats[t1]["goals_for"] != stats[t2]["goals_for"]: return False
                if stats[t1]["forfeits"] != stats[t2]["forfeits"]: return False
                return True

            if not are_tied(t, prev_t):
                current_pos = idx + 1
        else:
            current_pos = 1

        result_table.append({
            "position": current_pos,
            "team": t,
            "played": stats[t]["played"],
            "wins": stats[t]["wins"],
            "draws": stats[t]["draws"],
            "losses": stats[t]["losses"],
            "goals_for": stats[t]["goals_for"],
            "goals_against": stats[t]["goals_against"],
            "goal_difference": stats[t]["goals_for"] - stats[t]["goals_against"],
            "points": stats[t]["points"]
        })

    return result_table

