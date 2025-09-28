from utils.io import load_config
from utils.endpoints import get_daily_data

def main():
    # Load configuration
    config = load_config()
    
    # Get boxscores for a date
    print("Boxscores for 2024-08-28:")
    df_boxscores = get_daily_data("2024", "08", "28", config=config, data_type = "Boxscore")
    print(df_boxscores)

    # Get awards
    #print("\nMLB Awards:")
    #df_awards = get_awards(config=config)
    #print(df_awards)

if __name__ == "__main__":
    main()