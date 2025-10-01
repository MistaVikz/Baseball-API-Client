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

def build_full_url(base_url, credentials, year=None, month=None, day=None):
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
        day=day if day else ""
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