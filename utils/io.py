import json
import argparse
import datetime

def load_config(config_path="config/mlb_config.json"):
    """
    Loads the configuration file containing credentials and endpoint URLs.

    Args:
        config_path (str): Path to the configuration JSON file. Defaults to "config/mlb_config.json".

    Returns:
        dict: The configuration data as a dictionary.
    """
    with open(config_path, "r") as f:
        return json.load(f)
    
def get_command_line_args():
    parser = argparse.ArgumentParser(description="Get MLB data for a specific date.")
    parser.add_argument(
        "-c", "--config",
        type=str,
        default="config/mlb_config.json",
        help="Path to config file",
        dest="config"
    )
    parser.add_argument(
        "-d", "--date",
        type=str,
        required=False,
        default="2025-09-17",
        help="Date in YYYY-MM-DD format"
    )
    parser.add_argument(
        "-dt", "--data_type", "--datatype",
        type=str,
        required=False,
        default="Summary",
        help="Type of data to retrieve (e.g., Summary, Schedule, Transactions)",
        dest="data_type"
    )
    parser.add_argument(
        "-s", "--seasonal",
        type=str,
        required=False,
        default="2024",
        help="Season year (e.g., 2024) for season-specific data",
        dest="season"
    )
    parser.add_argument(
        "-st", "--season_type", "--season-type",
        type=lambda s: s.upper(),
        choices=["REG", "PRE"],
        required=False,
        default="REG",
        help="Season type: REG (regular) or PRE (preseason)",
        dest="season_type"
    )

    return parser.parse_args()

def get_request_type(args, config):
    """
    Determines if the command line arguments are for a league, daily, or transactions data request,
    using the config file to get valid types.

    Args:
        args (argparse.Namespace): Parsed command line arguments.
        config (dict): The configuration data as a dictionary.

    Returns:
        str: "League" if the request is for league data,
             "Daily" if for daily data,
             "Transactions" if for transactions data,
             or None if undetermined.
    """
    endpoints = config.get("ENDPOINTS", {})
    league_types = set(k.lower() for k in endpoints.get("League", {}).keys())
    daily_types = set(k.lower() for k in endpoints.get("Daily", {}).keys())
    transactions_types = set(k.lower() for k in endpoints.get("Transactions", {}).keys())
    season_types = set(k.lower() for k in endpoints.get("Seasonal", {}).keys())

    data_type = args.data_type.lower()
    if data_type in league_types:
        return "League"
    elif data_type in daily_types:
        return "Daily"
    elif data_type in transactions_types:
        return "Transactions"
    elif data_type in season_types:
        return "Seasonal"
    else:
        return None
    
def output_filename(data_type, year=None, month=None, day=None, season=None, season_type=None):
    """
    Generates a standardized output filename.

    Behavior:
      - If year is provided, include a date segment: YYYY, YYYY-MM or YYYY-MM-DD.
      - If no date provided but season/season_type are, include those instead.
      - Always start with the data_type.
    """
    # normalize data_type
    dt = str(data_type).lower()

    parts = [dt]

    # build date segment if any date parts provided
    date_parts = []
    if year:
        date_parts.append(str(year))
        if month:
            date_parts.append(str(month).zfill(2))
            if day:
                date_parts.append(str(day).zfill(2))
    if date_parts:
        parts.append("-".join(date_parts))

    # append seasonal info if provided
    if season:
        parts.append(str(season))
    if season_type:
        parts.append(str(season_type))

    # join with underscore and sanitize spaces
    filename = "_".join(parts).replace(" ", "_")
    return filename

def validate_date(date_str):
    """
    Validates that the date string is in YYYY-MM-DD format and is a valid date.

    Args:
        date_str (str): Date string to validate.

    Returns:
        bool: True if valid, False otherwise.
    """
    try:
        datetime.datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def validate_data_type(data_type, config):
    """
    Validates that the data_type exists in the config's ENDPOINTS.

    Args:
        data_type (str): The data type to validate.
        config (dict): The configuration data as a dictionary.

    Returns:
        bool: True if valid, False otherwise. If invalid, raises ValueError with valid options.
    """
    endpoints = config.get("ENDPOINTS", {})
    all_types = set()
    for section in endpoints.values():
        all_types.update(k.lower() for k in section.keys())
    if data_type.lower() in all_types:
        return True
    else:
        valid_types = []
        for section in endpoints.values():
            valid_types.extend(section.keys())
        raise ValueError(
            f"Invalid data_type: {data_type}. Must be one of: {', '.join(sorted(valid_types))}"
        )
    
def validate_season(season_str):
    """
    Validates that the season string is a four-digit year.

    Args:
        season_str (str): Season string to validate.

    Returns:
        bool: True if valid, False otherwise.
    """
    if len(season_str) == 4 and season_str.isdigit():
        return True
    return False
