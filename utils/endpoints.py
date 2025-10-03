import requests
import pandas as pd

def get_sportsradar_data(full_url, api_key):
    """
    Send a GET request to the given Sportradar API endpoint and return the JSON response.

    Args:
        full_url (str): The complete URL for the API endpoint.
        api_key (str): Your Sportradar API key.

    Returns:
        dict: The JSON response from the API.

    Raises:
        requests.exceptions.HTTPError: If the HTTP request returned an unsuccessful status code.
    """
    headers = {
        "accept": "application/json",
        "x-api-key": api_key
    }
    response = requests.get(full_url, headers=headers)
    response.raise_for_status()
    return response.json()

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

def get_daily_data(year, month, day, config, data_type):
    """
    Fetches and returns a DataFrame of daily data (schedule, summary) for a given date.

    Args:
        year (str): The year of the games (e.g., "2024").
        month (str): The month of the games (e.g., "08").
        day (str): The day of the games (e.g., "28").
        config (dict): Configuration dictionary containing credentials and endpoints.
        data_type (str): The type of daily data to fetch ("schedule", "summary").

    Returns:
        pd.DataFrame: DataFrame containing the requested daily data for the specified date.
    """
    credentials = config["CREDENTIALS"]
    api_key = credentials["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})
    daily_endpoints = endpoints.get("Daily", {})
    endpoint_url = daily_endpoints.get(data_type.lower())
    if not endpoint_url:
        print(f"{data_type} endpoint not found in config.")
        return pd.DataFrame()

    full_url = build_full_url(endpoint_url, credentials, year, month, day)

    try:
        data = get_sportsradar_data(full_url, api_key)
        # Extract games from response
        games = []
        if "league" in data and "games" in data["league"]:
            games = data["league"]["games"]
        elif "games" in data:
            games = data["games"]
        else:
            print("Could not find games in response.")
        if games:
            df = pd.json_normalize(games)
            return df
        else:
            print("No games found for this date.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()

def get_transactions_data(year, month, day, config):
    """
    Fetches and returns a DataFrame of transactions for a given date.

    Args:
        year (str): The year of the transactions (e.g., "2024").
        month (str): The month of the transactions (e.g., "08").
        day (str): The day of the transactions (e.g., "28").
        config (dict): Configuration dictionary containing credentials and endpoints.

    Returns:
        pd.DataFrame: DataFrame containing the transactions data for the specified date.
    """
    credentials = config["CREDENTIALS"]
    api_key = credentials["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})
    transactions_endpoints = endpoints.get("Transactions", {})
    endpoint_url = transactions_endpoints.get("transactions")
    if not endpoint_url:
        print("Transactions endpoint not found in config.")
        return pd.DataFrame()

    full_url = build_full_url(endpoint_url, credentials, year, month, day)

    try:
        data = get_sportsradar_data(full_url, api_key)
        # Extract transactions from players
        transactions = []
        players = data.get("players", [])
        for player in players:
            player_info = {
                "player_id": player.get("id"),
                "first_name": player.get("first_name"),
                "last_name": player.get("last_name"),
                "full_name": player.get("full_name"),
                "position": player.get("position"),
                "primary_position": player.get("primary_position"),
                "status": player.get("status"),
                "jersey_number": player.get("jersey_number"),
            }
            for txn in player.get("transactions", []):
                txn_copy = txn.copy()
                txn_copy.update(player_info)
                transactions.append(txn_copy)
        if transactions:
            df = pd.json_normalize(transactions)
            return df
        else:
            print("No transactions found for this date.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()
    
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

def get_league_data(config, data_type):
    """
    Fetches and returns a DataFrame of league data (e.g., injuries, depth charts, hierarchy, venues, etc.).
    Uses custom flattening for nested structures, but for venues just normalizes the venues list.
    """
    credentials = config["CREDENTIALS"]
    api_key = credentials["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})
    league_endpoints = endpoints.get("League", {})
    
    endpoint_url = league_endpoints.get(data_type.lower())
    if not endpoint_url:
        print(f"{data_type} endpoint not found in config.")
        return pd.DataFrame()
    
    full_url = build_full_url(endpoint_url, credentials)

    try:
        data = get_sportsradar_data(full_url, api_key)
        if data_type.lower() == "league_hierarchy":
            records = flatten_teams_hierarchy(data)
            return pd.DataFrame(records)
        elif data_type.lower() == "venues":
            venues = data.get("venues", [])
            return pd.json_normalize(venues)
        else:
            # Use your general flatten_nested for other types
            if "teams" in data:
                records = flatten_nested(data["teams"])
            elif "leagues" in data:
                records = flatten_nested(data["leagues"])
            else:
                records = flatten_nested(data)
            return pd.DataFrame(records) if records else pd.DataFrame()
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()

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

def get_season_data(season, config, data_type):
    """
    Fetches and returns a DataFrame of season data (e.g., rankings) for a given season.

    Args:
        season (str): The season year (e.g., "2024").
        config (dict): Configuration dictionary containing credentials and endpoints.
        data_type (str): The type of season data to fetch ("rankings").

    Returns:
        pd.DataFrame: DataFrame containing the requested season data for the specified season.
    """
    credentials = config["CREDENTIALS"]
    api_key = credentials["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})
    season_endpoints = endpoints.get("Season", {})
    endpoint_url = season_endpoints.get(data_type.lower())
    if not endpoint_url:
        print(f"{data_type} endpoint not found in config.")
        return pd.DataFrame()

    full_url = build_full_url(endpoint_url, credentials, season=season)
    
    try:
        data = get_sportsradar_data(full_url, api_key)
        # Flatten teams with rankings from the nested structure
        league = data.get("league", {})
        season_data = league.get("season", {})
        leagues = season_data.get("leagues", [])
        records = flatten_season_rankings(leagues)
        if records:
            return pd.DataFrame(records)
        else:
            print("No rankings found for this season.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()