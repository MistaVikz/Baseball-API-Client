import requests
import pandas as pd
import json

def load_api_key(config_path="config/mlb_config.json"):
    with open(config_path, "r") as f:
        config = json.load(f)
    return config["API_KEY"]

def get_sportsradar_data(endpoint, api_key, params=None):
    headers = {
        "accept": "application/json",
        "x-api-key": api_key
    }
    response = requests.get(endpoint, headers=headers, params=params)
    response.raise_for_status()
    return response.json()

def main():
    # Example usage for MLB awards
    api_key = load_api_key()
    endpoint = "https://api.sportradar.com/mlb/trial/v8/en/league/awards/list.json"
    data = get_sportsradar_data(endpoint, api_key)
    awards = data.get("awards", [])
    df = pd.DataFrame(awards)
    print(df)

if __name__ == "__main__":
    main()