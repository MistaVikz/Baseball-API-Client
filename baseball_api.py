from utils.io import load_config, get_command_line_args, get_request_type, output_filename, validate_date, validate_data_type, validate_season, output_filename, print_endpoints
from utils.endpoints import get_daily_data, get_transactions_data, get_league_data, get_season_data

def main():
    # Parse command line arguments
    args = get_command_line_args()
    
    # Load/validate configuration
    config = load_config(config_path = args.config)

    # Validate inputs and determine request type
    request_type = None
    if(args.date is not None):
        if not validate_date(args.date):
            raise ValueError(f"Invalid date format: {args.date}. Use YYYY-MM-DD.")
    if(args.season is not None):
        if not validate_season(args.season):
            raise ValueError(f"Invalid season format: {args.season}. Use a four-digit year like 2024.")
    if(args.data_type is not None):
        if not validate_data_type(args.data_type, config):
            raise ValueError(f"Invalid data_type: {args.data_type}. Must be one of: {', '.join(sorted(validate_data_type.__defaults__[1]['ENDPOINTS'].keys()))}")    
        request_type = get_request_type(args, config)
    
    if request_type is None:
        # Main Menu: Print available endpoints
        print_endpoints(config)
    else:
        # Use command line arguments to make request
        if request_type == 'Daily':
            data_type = args.data_type
            year, month, day = args.date.split("-")
            print(f"{request_type} Request for {args.data_type}: {year}-{month}-{day}:")
            df = get_daily_data(year, month, day, config, data_type)
            print(df)
            output_file = f"output/{output_filename(data_type, year, month, day)}.csv"

        elif request_type == 'Transactions':
            data_type = args.data_type
            year, month, day = args.date.split("-")
            print(f"{request_type} Request for {args.data_type}: {year}-{month}-{day}:")
            df = get_transactions_data(year, month, day, config)
            print(df)
            output_file = f"output/{output_filename(data_type, year, month, day)}.csv"

        elif request_type == 'League':
            data_type = args.data_type
            print(f"{request_type} Request for {args.data_type}:")
            df = get_league_data(config, data_type)
            print(df)
            output_file = f"output/{output_filename(data_type, year, month, day)}.csv"

        elif request_type == 'Seasonal':
            data_type = args.data_type
            season = args.season
            season_type = args.season_type
            print(f"{request_type} Request for {args.data_type}: {season} {season_type}")
            df = get_season_data(season, config, data_type)
            print(df)
            output_file = f"output/{output_filename(data_type, season=season, season_type=season_type)}.csv"
        else:
            raise ValueError(f"Could not determine request type for data_type: {args.data_type}")

        # Output to CSV
        df.to_csv(output_file, index=False)
        print(f"Data exported to {output_file}")

    # TODO
    # 3. Add main menu for interactive use
    # 4. Add team id and player id lookups
    # 5. Add logging instead of print statements

if __name__ == "__main__":
    main()