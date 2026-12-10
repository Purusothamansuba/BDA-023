from pathlib import Path
import pandas as pd

NASA_PATH = Path("data/raw/NASA_POWER/nasa_power_daily.csv")


def main() -> None:
    df = pd.read_csv(NASA_PATH, nrows=200)
    print("Columns:", list(df.columns))
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()