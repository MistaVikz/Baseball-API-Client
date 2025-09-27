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

def get_boxscores_for_date(year, month, day, config):
    """
    Fetches and returns a DataFrame of boxscores for a given date and league.

    Args:
        year (str): The year of the games (e.g., "2024").
        month (str): The month of the games (e.g., "08").
        day (str): The day of the games (e.g., "28").
        config (dict): Configuration dictionary containing API key and endpoints.

    Returns:
        pd.DataFrame: DataFrame containing boxscore data for the specified date.
    """
    api_key = config["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})
    boxscore_endpoint = endpoints.get("Boxscore")
    if not boxscore_endpoint:
        print("Boxscore endpoint not found in config.")
        return pd.DataFrame()

    full_url = f"{boxscore_endpoint}{year}/{month}/{day}/boxscore.json"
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

def get_awards(config):
    """
    Fetches and returns a DataFrame of MLB awards.

    Args:
        config (dict): Configuration dictionary containing API key and endpoints.

    Returns:
        pd.DataFrame: DataFrame containing MLB awards data.
    """
    api_key = config["API_KEY"]
    endpoints = config.get("ENDPOINTS", {})
    awards_endpoint = endpoints.get("Awards")
    if not awards_endpoint:
        print("Awards endpoint not found in config.")
        return pd.DataFrame()

    try:
        data = get_sportsradar_data(awards_endpoint, api_key)
        if data and "awards" in data:
            df = pd.DataFrame(data["awards"])
            return df
        else:
            print("No awards data found.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error: {e}")
        return pd.DataFrame()