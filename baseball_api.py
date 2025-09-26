import requests
import pandas as pd
import json


# Load Key from config file 
with open("config.json", "r") as f:
    config = json.load(f)
API_KEY = config["API_KEY"]

# Example API endpoint for MLB API
url = "https://api.sportradar.com/mlb/trial/v8/en/league/awards/list.json"

def main():
    headers = {
        "accept": "application/json",
        "x-api-key": API_KEY
    }

    response = requests.get(url, headers=headers)
    data = response.json()
    print(data)

    # Convert to DataFrame
    awards = data.get("awards", [])
    df = pd.DataFrame(awards)
    print(df)

if __name__ == "__main__":
    main()