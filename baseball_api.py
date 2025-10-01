from utils.io import load_config, get_command_line_args, get_request_type
from utils.endpoints import get_daily_data, get_transactions_data

def main():
    # Parse command line arguments
    args = get_command_line_args()
    
    # Load configuration and determine request type
    config = load_config(config_path = args.config)
    request_type = get_request_type(args, config)
    
    # Handle requests based on type
    if request_type == 'Daily':
        data_type = args.data_type
        year, month, day = args.date.split("-")
        print(f"{request_type} Request for {args.data_type}: {year}-{month}-{day}:")
        df = get_daily_data(year, month, day, config, data_type)
        print(df)
    elif request_type == 'Transactions':
        data_type = args.data_type
        year, month, day = args.date.split("-")
        print(f"{request_type} Request for {args.data_type}: {year}-{month}-{day}:")
        df = get_transactions_data(year, month, day, config)
        print(df)
    elif request_type == 'League':
        print("League data requests are not yet implemented.")


    # Get transactions for a date DOESN'T WORK ENDPOINT IS SLIGHTLY DIFFERENT
    # print("\nTransactions for 2024-08-28:")
    # df_transactions = get_daily_data("2024", "08", "28", config=config, data_type = "Transactions")
    # print(df_transactions)

    # Get awards
    #print("\nMLB Awards:")
    #df_awards = get_awards(config=config)
    #print(df_awards)

if __name__ == "__main__":
    main()