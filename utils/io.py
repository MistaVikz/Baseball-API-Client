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
    """
    Parse command line arguments used by the CLI.

    Returns:
        argparse.Namespace: Parsed arguments with these attributes:
            - config (str): Path to config JSON (default "config/mlb_config.json").
            - date (str|None): Date string in YYYY-MM-DD format (optional).
            - data_type (str|None): Type of data to retrieve (e.g., "schedule", "standings").
            - season (str|None): Season year (e.g., "2024") for season-specific requests.
            - season_type (str|None): Season type ("REG" or "PRE"), uppercased when provided.
    """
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
        help="Date in YYYY-MM-DD format"
    )
    parser.add_argument(
        "-dt", "--data_type", "--datatype",
        type=str,
        required=False,
        help="Type of data to retrieve (e.g., Summary, Schedule, Transactions)",
        dest="data_type"
    )
    parser.add_argument(
        "-s", "--seasonal",
        type=str,
        required=False,
        help="Season year (e.g., 2024) for season-specific data",
        dest="season"
    )
    parser.add_argument(
        "-st", "--season_type", "--season-type",
        type=lambda s: s.upper(),
        choices=["REG", "PRE"],
        required=False,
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

def display_main_menu(config=None, config_path="config/mlb_config.json"):
    """
    Print a numbered main menu of available endpoints to the console.

    Behavior:
      - If `config` dict is provided it will be used; otherwise the function loads
        configuration from `config_path` using `load_config()`.
      - Lists each endpoint as a sequentially numbered entry and shows only the
        category and endpoint key (e.g. "1: League - injuries"). Endpoint URLs
        are intentionally not printed.
      - If a category value in ENDPOINTS is not a dict (single entry), the menu
        prints the category name for that entry.
      - The function prints header/footer separators for readability and returns None.

    Examples of printed lines:
      Available Endpoints:
      ----------------------------------------------
      1: League - injuries
      2: League - teams
      3: Daily - schedule
      4: Transactions - transactions
      5. Misc
      ----------------------------------------------
    """
    try:
        if config is None:
            config = load_config(config_path)
    except Exception as e:
        print(f"Unable to load config from {config_path}: {e}")
        return

    endpoints = config.get("ENDPOINTS", {})
    if not endpoints:
        print("No ENDPOINTS found in config.")
        return

    print("\nAvailable Endpoints:")
    print("----------------------------------------------")
    idx = 1
    for category, mapping in endpoints.items():
        if isinstance(mapping, dict):
            for name in mapping.keys():
                print(f"{idx}: {category} - {name}")
                idx += 1
        else:
            # single entry under category (mapping is not a dict) — print category only
            print(f"{idx}. {category}")
            idx += 1
    print("----------------------------------------------\n")

def get_selection(selection, config):
    """
    Maps a numeric selection from the main menu to its corresponding (category, name).

    Args:
        selection (int or str): The numeric selection input by the user.
        config (dict): The configuration data as a dictionary.

    Returns:
        tuple: (category, name) or (None, None) if invalid.
    """
    try:
        sel = int(selection)
    except (TypeError, ValueError):
        return None, None

    if sel < 1:
        return None, None

    endpoints = config.get("ENDPOINTS", {})
    idx = 1
    for category, mapping in endpoints.items():
        if isinstance(mapping, dict):
            for name in mapping.keys():
                if idx == sel:
                    return category, name
                idx += 1
        else:
            if idx == sel:
                return category, None
            idx += 1
    return None, None

def get_date_input(date_str=None, prompt="Enter date (YYYY-MM-DD): "):
    """
    Parse and return a date as (year, month, day) strings.

    Args:
        date_str (str | None): Optional date string to parse. If None, function
            prompts the user.
        prompt (str): Prompt string used when asking the user for input.

    Returns:
        tuple: (year, month, day) as strings on success (e.g., ("2024","07","05")).
               Returns (None, None, None) for empty or invalid input.
    """
    if date_str is None:
        date_str = input(prompt).strip()

    if not date_str:
        return None, None, None

    # Accept non-zero-padded month/day like "2024-7-5" and normalize
    parts = date_str.split("-")
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        y = parts[0]
        m = parts[1].zfill(2)
        d = parts[2].zfill(2)
        normalized = f"{y}-{m}-{d}"
    else:
        normalized = date_str

    if not validate_date(normalized):
        return None, None, None

    year, month, day = normalized.split("-")
    return year, month, day

def get_season_input(season_str=None, season_type=None,
                     prompt_season="Enter season (YYYY): ",
                     prompt_type="Enter season type (REG/PRE) [REG]: "):
    """
    Parse and return a date as (year, month, day) strings.

    Args:
        date_str (str | None): Optional date string to parse. If None, function
            prompts the user.
        prompt (str): Prompt string used when asking the user for input.

    Returns:
        tuple: (year, month, day) as strings on success (e.g., ("2024","07","05")).
               Returns (None, None, None) for empty or invalid input.
    """
    # get season
    if season_str is None:
        season_str = input(prompt_season).strip()

    if not season_str:
        return None, None

    if not validate_season(season_str):
        return None, None

    # get/normalize season type
    if season_type is None:
        st = input(prompt_type).strip()
        season_type = st.upper() if st else "REG"
    else:
        season_type = str(season_type).upper()

    if season_type not in ("REG", "PRE"):
        return None, None

    return season_str, season_type

def output_filename(data_type, year=None, month=None, day=None, season=None, season_type=None):
    """
    Generate a standardized filename for exported data.

    Args:
        data_type (str): Primary data type name used as the filename prefix.
        year (str|int, optional): Year component for date-based filenames.
        month (str|int, optional): Month component (1-12). Will be zero-padded.
        day (str|int, optional): Day component (1-31). Will be zero-padded.
        season (str|int, optional): Season year to include when not using a date.
        season_type (str, optional): Season type (e.g., "REG", "PRE") to append.

    Returns:
        str: A sanitized filename string (no file extension).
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
