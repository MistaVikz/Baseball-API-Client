import requests
import pandas as pd
from .helpers import *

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
    Fetches and returns a DataFrame of transactions data for a given date.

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
    Fetch league-level data and return it as a pandas DataFrame.

    Specialized flattening is applied based on data_type:
    - If data_type == "league_hierarchy" (case-insensitive) -> flatten_teams_hierarchy
    - If data_type == "venues" -> pd.json_normalize on the "venues" list
    - Otherwise -> flatten_nested on "teams", "leagues", or the top-level response

    Args:
        config (dict): Configuration dictionary containing "CREDENTIALS" and "ENDPOINTS".
        data_type (str): The endpoint key under the "League" section (case-insensitive).

    Returns:
        pandas.DataFrame: DataFrame of the requested league data. Returns an empty
        DataFrame if the endpoint is not configured, if no records are found, or
        if an error occurs during the request/processing.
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
        
        # Use specialized flatteners for certain data types
        if data_type.lower() == "league_hierarchy":
            records = flatten_teams_hierarchy(data)
            return pd.DataFrame(records)
        elif data_type.lower() == "venues":
            venues = data.get("venues", [])
            return pd.json_normalize(venues)
        else:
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
    Fetch season-scoped data and return it as a pandas DataFrame.

    Specialized flattening is applied based on data_type:
    - If the requested endpoint key equals "seasonal_awards" (case-insensitive),
      the response is flattened with flatten_season_awards().
    - Otherwise the function attempts to locate season/leagues structures in the
      response and passes them to flatten_season_rankings().

    Args:
        season (str): Season year (e.g., "2024").
        config (dict): Configuration dictionary containing "CREDENTIALS", "ENDPOINTS",
            and optional "DEFAULTS".
        data_type (str): The seasonal endpoint key to fetch (case-insensitive).
        season_type (str, optional): Season type ("REG" or "PRE"). If omitted the
            default from config["DEFAULTS"]["SEASON_TYPE"] is used (falling back to "REG").

    Returns:
        pandas.DataFrame: DataFrame of the requested seasonal data. Returns an empty
        DataFrame if the endpoint is not found, if no records are produced, or if
        an error occurs during the request/processing.
    """
    credentials = config.get("CREDENTIALS", {}) or {}
    api_key = credentials.get("API_KEY")
    endpoints = config.get("ENDPOINTS", {}) or {}

    section = None
    endpoint_key = None
    target_key = data_type.lower()
    for sec_map in endpoints.values():
        if isinstance(sec_map, dict):
            for k in sec_map.keys():
                if k.lower() == target_key:
                    section = sec_map
                    endpoint_key = k
                    break
        if section:
            break

    if section is None or endpoint_key is None:
        return pd.DataFrame()

    endpoint_url = section.get(endpoint_key)

    if season_type is None:
        season_type = config.get("DEFAULTS", {}).get("SEASON_TYPE", "REG")

    full_url = build_full_url(endpoint_url, credentials, season=str(season), season_type=str(season_type))

    try:
        data = get_sportsradar_data(full_url, api_key)

        # Use the seasonal awards flattener only when the requested key is 'seasonal_awards'
        if target_key == "seasonal_awards":
            records = flatten_season_awards(data)
            return pd.DataFrame(records) if records else pd.DataFrame()

        # Otherwise treat as rankings/standings-style seasonal data
        if isinstance(data, dict):
            league = data.get("league", {}) or {}
            season_block = league.get("season") or data.get("season") or {}
            leagues = season_block.get("leagues") or data.get("leagues") or []
        else:
            leagues = []

        records = flatten_season_rankings(leagues)
        return pd.DataFrame(records) if records else pd.DataFrame()
    except Exception:
        return pd.DataFrame()