import requests
import pandas as pd
from .helpers import flatten_nested, flatten_teams_hierarchy, flatten_season_rankings, flatten_season_awards, build_full_url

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

def get_season_data(season, config, data_type, season_type=None):
    """
    Fetches and returns a DataFrame of season data (rankings or season_awards) for a given season.
    Looks up the endpoint by searching all ENDPOINTS sections so it works whether the config
    section is named "Season", "Seasonal" or anything else.

    Args:
        season (str|int): Season year (e.g., "2024" or 2024).
        config (dict): Configuration dictionary containing credentials and endpoints.
        data_type (str): The type of season data to fetch (e.g., "rankings", "season_awards").
        season_type (str, optional): Season type placeholder (e.g., "REG", "PRE"). If None,
            will fall back to config DEFAULTS.SEASON_TYPE or "REG".
    Returns:
        pd.DataFrame: DataFrame containing the requested season data.
    """
    credentials = config["CREDENTIALS"]
    api_key = credentials["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})

    # Find the endpoints section that contains this data_type (case-insensitive)
    section = None
    endpoint_key = None
    for sec_name, sec_map in endpoints.items():
        for k in sec_map.keys():
            if k.lower() == data_type.lower():
                section = sec_map
                endpoint_key = k
                break
        if section:
            break

    if section is None or endpoint_key is None:
        print(f"{data_type} endpoint not found in config.")
        return pd.DataFrame()

    endpoint_url = section.get(endpoint_key)

    # determine season_type: explicit arg -> config DEFAULTS -> fallback "REG"
    if season_type is None:
        season_type = config.get("DEFAULTS", {}).get("SEASON_TYPE", "REG")
    # ensure season and season_type are strings
    season_str = str(season) if season is not None else ""
    season_type_str = str(season_type) if season_type is not None else ""

    full_url = build_full_url(endpoint_url, credentials, season=season_str, season_type=season_type_str)

    try:
        data = get_sportsradar_data(full_url, api_key)

        dt = data_type.lower()
        if dt in {"season_awards", "seasonal_awards", "season-awards", "awards"}:
            records = flatten_season_awards(data)
            if records:
                return pd.DataFrame(records)
            else:
                print("No awards found for this season.")
                return pd.DataFrame()

        # Default: treat as rankings / nested season structure
        league = data.get("league", {})
        season_data = league.get("season", {}) or data.get("season", {})
        leagues = season_data.get("leagues", []) or data.get("leagues", [])
        records = flatten_season_rankings(leagues)
        if records:
            return pd.DataFrame(records)
        else:
            print("No rankings found for this season.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()