from utils.io import load_config, get_command_line_args
from utils.endpoints import get_daily_data

def main():
    # Parse command line arguments
    args = get_command_line_args()
    
    # Load configuration
    config = load_config(config_path = args.config)
    
    # Get Daily Data
    year, month, day = args.date.split("-")
    print(f"{args.data_type} for {year}-{month}-{day}:")
    df = get_daily_data(year, month, day, config=config, data_type = "Summary")
    print(df)

    # Too many requests in a short time will lead to being temporarily blocked. Switch to command line argument for one request at a time

    # Get schedules for a date
    # print("\nSchedules for 2024-08-28:")
    # df_schedules = get_daily_data("2024", "08", "28", config=config, data_type = "Schedule")
    # print(df_schedules)

    # Get transactions for a date DOESN'T WORK ENDPOINT IS SLIGHTLY DIFFERENT
    # print("\nTransactions for 2024-08-28:")
    # df_transactions = get_daily_data("2024", "08", "28", config=config, data_type = "Transactions")
    # print(df_transactions)

    # Get summary for a date
    # print("\nSummary for 2024-08-28:")
    # df_summary = get_daily_data("2024", "08", "28", config=config, data_type = "Summary")
    # print(df_summary)

    # Get awards
    #print("\nMLB Awards:")
    #df_awards = get_awards(config=config)
    #print(df_awards)

if __name__ == "__main__":
    main()