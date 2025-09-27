import requests
import pandas as pd
import json

def load_config(config_path="config/mlb_config.json"):
    with open(config_path, "r") as f:
        return json.load(f)

def get_sportsradar_data(full_url, api_key):
    headers = {
        "accept": "application/json",
        "x-api-key": api_key
    }
    response = requests.get(full_url, headers=headers)
    response.raise_for_status()
    return response.json()

def get_boxscores_for_date(year, month, day, league="MLB"):
    """
    Fetches and returns a DataFrame of boxscores for a given date and league.
    """
    config = load_config()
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
    except requests.exceptions.HTTPError as e:
        print(f"HTTP error: {e}")
        print("Response content:", e.response.text)
        return pd.DataFrame()

def get_awards():
    """
    Fetches and returns a DataFrame of MLB awards.
    """
    config = load_config()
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
    except requests.exceptions.HTTPError as e:
        print(f"HTTP error: {e}")
        print("Response content:", e.response.text)
        return pd.DataFrame()

def main():
    # Example: Get boxscores for a date
    print("Boxscores for 2024-08-28:")
    df_boxscores = get_boxscores_for_date("2024", "08", "28", league="MLB")
    print(df_boxscores)

    # Example: Get awards
    print("\nMLB Awards:")
    df_awards = get_awards()
    print(df_awards)

if __name__ == "__main__":
    main()