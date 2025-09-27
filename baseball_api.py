from utils.io import load_config
from utils.endpoints import get_boxscores_for_date, get_awards

def main():
    config = load_config()
    
    # Example: Get boxscores for a date
    print("Boxscores for 2024-08-28:")
    df_boxscores = get_boxscores_for_date("2024", "08", "28", league="MLB", config=config)
    print(df_boxscores)

    # Example: Get awards
    print("\nMLB Awards:")
    df_awards = get_awards(config=config)
    print(df_awards)

if __name__ == "__main__":
    main()