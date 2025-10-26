def build_full_url(base_url, credentials, year=None, month=None, day=None, season=None, season_type=None, **path_vars):
    """
    Constructs the full URL for the API request based on the base URL, credentials,
    and arbitrary path parameters.

    Args:
        base_url (str): The base URL for the API endpoint, with placeholders such as
                        {access_level}, {language_code}, {year}, {month}, {day},
                        {season}, {season_type}, etc.
        credentials (dict): Dictionary containing 'ACCESS_LEVEL' and 'LANGUAGE_CODE'.
        year, month, day, season, season_type (str, optional): Common path variables.
        **path_vars: Any additional placeholders required by the endpoint.

    Returns:
        str: The constructed full URL.
    """
    fmt = {
        "access_level": credentials.get("ACCESS_LEVEL"),
        "language_code": credentials.get("LANGUAGE_CODE"),
        "year": year or "",
        "month": month or "",
        "day": day or "",
        "season": season or "",
        "season_type": season_type or "",
    }
    # Merge any other provided path variables
    for k, v in path_vars.items():
        fmt[k] = v if v is not None else fmt.get(k, "")

    return base_url.format(**fmt)

def flatten_nested(data, parent_info=None):
    """
    Recursively flatten an arbitrary nested JSON-like structure into a list of records.

    Behavior:
    - Walks dicts and lists depth-first.
    - For dict nodes, scalar (non-dict, non-list) fields become part of the current
      context and are propagated to child records.
    - For list nodes, each element is processed independently and may produce one or
      more records.
    - A record is emitted for a leaf dict (a dict without dict/list values) and will
      include all scalar fields from its parent context.

    Args:
        data (dict | list): The JSON-like structure to flatten.
        parent_info (dict, optional): Context accumulated from parent levels. Used
            internally for recursion; callers typically omit this.

    Returns:
        list[dict]: A list of flat records (dicts) where each record represents one
        leaf node with parent context merged in.
    """
    if parent_info is None:
        parent_info = {}

    records = []

    if isinstance(data, dict):
        # Separate out non-list/dict fields for context
        context = {k: v for k, v in data.items() if not isinstance(v, (list, dict))}
        combined_info = {**parent_info, **context}
        # For each list/dict field, recurse
        for k, v in data.items():
            if isinstance(v, list):
                for item in v:
                    records.extend(flatten_nested(item, combined_info))
            elif isinstance(v, dict):
                records.extend(flatten_nested(v, combined_info))
        # If there are no list/dict fields, this is a leaf node
        if all(not isinstance(v, (list, dict)) for v in data.values()):
            records.append(combined_info)
    elif isinstance(data, list):
        for item in data:
            records.extend(flatten_nested(item, parent_info))
    return records

def flatten_teams_hierarchy(data, parent_info=None):
    """
    Flatten a nested league/division/team hierarchy into a flat list of team records.

    Behavior:
    - Traverses structures that contain leagues, divisions and teams.
    - When a 'teams' list is encountered each team element yields one record.
    - Each team record merges scalar fields from parent contexts (league/division)
      so that the returned record contains both team attributes and relevant
      parent metadata.
    - Recursion continues into child dict/list values to discover additional teams.

    Args:
        data (dict | list): The hierarchy to flatten. Expected keys include 'leagues',
            'divisions', and 'teams', but the routine is tolerant of alternate shapes.
        parent_info (dict, optional): Context accumulated from parent levels. Used
            internally for recursion; callers typically omit this.

    Returns:
        list[dict]: A list of team records. Each record contains team scalar fields
        plus any parent context (e.g., league alias, division alias).
    """
    if parent_info is None:
        parent_info = {}

    records = []

    if isinstance(data, dict):
        # If this dict has a 'teams' key, process each team
        if "teams" in data and isinstance(data["teams"], list):
            for team in data["teams"]:
                # Combine parent info with team info (excluding nested lists/dicts)
                team_info = {k: v for k, v in team.items() if not isinstance(v, (list, dict))}
                record = {**parent_info, **team_info}
                records.append(record)
        # Recurse into all dict/list values except 'teams'
        for k, v in data.items():
            if k != "teams" and isinstance(v, (dict, list)):
                next_parent = {**parent_info}
                if not isinstance(v, list):
                    next_parent[k] = v
                records.extend(flatten_teams_hierarchy(v, next_parent))
    elif isinstance(data, list):
        for item in data:
            records.extend(flatten_teams_hierarchy(item, parent_info))
    return records

def flatten_season_rankings(data, parent_info=None):
    """
    Flatten season rankings/standings structures into a flat list of team records.

    Behavior:
    - Walks nested structures that contain season -> leagues -> divisions -> teams.
    - When a 'teams' list is encountered each team element yields one record.
    - Team 'rank' dict (if present) is expanded into prefixed fields: rank_<key>.
    - Parent context (e.g., league alias, division alias) is merged into each team record.

    Args:
        data (dict | list): The season rankings JSON fragment (or list of such fragments).
        parent_info (dict, optional): Context accumulated from parent levels. Used
            internally for recursion; callers typically omit this.

    Returns:
        list[dict]: A list of flattened team ranking records. Rank fields are flattened
        with the 'rank_' prefix (e.g., rank_division, rank_league).
    """
    if parent_info is None:
        parent_info = {}

    records = []

    if isinstance(data, dict):
        # If this dict has a 'teams' key, process each team
        if "teams" in data and isinstance(data["teams"], list):
            for team in data["teams"]:
                # Combine parent info with team info (excluding nested lists/dicts except 'rank')
                team_info = {k: v for k, v in team.items() if not isinstance(v, (list, dict)) or k == "rank"}
                # If 'rank' is a dict, flatten it into the record
                rank_info = team_info.pop("rank", {})
                record = {**parent_info, **team_info}
                if isinstance(rank_info, dict):
                    record.update({f"rank_{k}": v for k, v in rank_info.items()})
                records.append(record)
        # Recurse into all dict/list values except 'teams'
        for k, v in data.items():
            if k != "teams" and isinstance(v, (dict, list)):
                next_parent = {**parent_info}
                if not isinstance(v, list):
                    next_parent[k] = v
                records.extend(flatten_season_rankings(v, next_parent))
    elif isinstance(data, list):
        for item in data:
            records.extend(flatten_season_rankings(item, parent_info))
    return records

def flatten_season_awards(data):
    """
    Flatten season awards JSON into a list of records, one per recipient.

    Args:
        data (dict): JSON response for season awards (expects top-level 'league', 'season', 'awards').

    Returns:
        list[dict]: Flattened records where each record contains:
            - league_* fields (from data['league'])
            - season_* fields (from data['season'])
            - award_* fields (from award object)
            - recipient_* fields (from each recipient)
            - recipient_team_* fields (if recipient has a 'team' object)
    """
    records = []
    if not isinstance(data, dict):
        return records

    # Top-level context
    league_ctx = data.get("league", {}) or {}
    season_ctx = data.get("season", {}) or {}

    # Normalize simple league/season fields (prefix them)
    league_info = {f"league_{k}": v for k, v in league_ctx.items() if not isinstance(v, (list, dict))}
    season_info = {f"season_{k}": v for k, v in season_ctx.items() if not isinstance(v, (list, dict))}

    awards = data.get("awards", []) or []
    for award_entry in awards:
        award = award_entry.get("award", {}) or {}
        # Base award info (exclude recipients)
        award_info = {f"award_{k}": v for k, v in award.items() if k != "recipients" and not isinstance(v, (list, dict))}
        recipients = award.get("recipients", []) or []
        if not recipients:
            # still emit a row for awards with no recipients
            record = {}
            record.update(league_info)
            record.update(season_info)
            record.update(award_info)
            records.append(record)
            continue

        for recip in recipients:
            record = {}
            record.update(league_info)
            record.update(season_info)
            record.update(award_info)

            # Recipient simple fields
            for k, v in recip.items():
                if k == "team" and isinstance(v, dict):
                    # Flatten team under recipient_team_*
                    for tk, tv in v.items():
                        record[f"recipient_team_{tk}"] = tv
                elif not isinstance(v, (list, dict)):
                    record[f"recipient_{k}"] = v
                else:
                    # For any other nested dict/list under recipient, include as-is under a prefixed key
                    record[f"recipient_{k}"] = v
            records.append(record)

    return records