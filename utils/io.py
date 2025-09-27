import json

def load_config(config_path="config/mlb_config.json"):
    """
    Loads the configuration file containing API keys and endpoint URLs.

    Args:
        config_path (str): Path to the configuration JSON file. Defaults to "config/mlb_config.json".

    Returns:
        dict: The configuration data as a dictionary.
    """
    with open(config_path, "r") as f:
        return json.load(f)