def build_full_url(base_url, credentials, year=None, month=None, day=None, season=None):
    """
    Constructs the full URL for the API request based on the base URL, credentials, and date parameters.

    Args:
        base_url (str): The base URL for the API endpoint, with placeholders for access_level, language_code, year, month, day.
        credentials (dict): Dictionary containing 'access_level' and 'language_code'.
        year (str, optional): The year of the games (e.g., "2024").
        month (str, optional): The month of the games (e.g., "08").
        day (str, optional): The day of the games (e.g., "28").

    Returns:
        str: The constructed full URL.
    """
    url = base_url.format(
        access_level=credentials["ACCESS_LEVEL"],
        language_code=credentials["LANGUAGE_CODE"],
        year=year if year else "",
        month=month if month else "",
        day=day if day else "",
        season = season if season else ""
    )
    return url

def flatten_nested(data, parent_info=None):
    """
    Recursively flattens nested lists of dicts, producing a record for each leaf dict.
    Each record includes all parent context.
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
    Recursively flattens all teams in a nested league/division structure.
    Each team record includes info from its parent league/division(s).
    Stops at the team level (does not flatten venue/colors/etc).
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
                # For context, add this level's info (excluding nested structures)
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
    Recursively flattens all teams in a nested season rankings structure.
    Each team record includes info from its parent league/division(s) and its rank.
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
                # For context, add this level's info (excluding nested structures)
                next_parent = {**parent_info}
                if not isinstance(v, list):
                    next_parent[k] = v
                records.extend(flatten_season_rankings(v, next_parent))
    elif isinstance(data, list):
        for item in data:
            records.extend(flatten_season_rankings(item, parent_info))
    return records