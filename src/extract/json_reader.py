import pandas as pd

def read_accounts_json(filepath="data/raw/accounts.json"):
    """
    Extract raw account data from JSON.
    No cleaning here — same principle as CSV and Excel extraction.
    """
    df = pd.read_json(filepath)
    return df

if __name__ == "__main__":
    df = read_accounts_json()
    print(f"Read {len(df)} rows from accounts.json")
    print(df.dtypes)
    print(df.head())