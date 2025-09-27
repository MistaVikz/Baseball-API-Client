from utils.io import load_config
from utils.endpoints import get_boxscores_for_date, get_awards

def main():
    # Load configuration
    config = load_config()
    
    # Get boxscores for a date
    print("Boxscores for 2024-08-28:")
    df_boxscores = get_boxscores_for_date("2024", "08", "28", config=config)
    print(df_boxscores)

    # Get awards
    print("\nMLB Awards:")
    df_awards = get_awards(config=config)
    print(df_awards)

if __name__ == "__main__":
    main()