import pandas as pd

def read_transactions_csv(filepath="data/raw/transactions.csv"):
    """
    Extract raw transaction data from CSV.
    No cleaning happens here — just reading the file as-is,
    so we preserve an honest record of what the source data looked like.
    """
    df = pd.read_csv(filepath)
    return df

if __name__ == "__main__":
    df = read_transactions_csv()
    print(f"Read {len(df)} rows from transactions.csv")
    print(df.dtypes)
    print(df.head())