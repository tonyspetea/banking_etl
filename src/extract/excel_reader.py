import pandas as pd

def read_customers_excel(filepath="data/raw/customers.xlsx"):
    """
    Extract raw customer data from Excel.
    No cleaning here — just reading, same principle as CSV extraction.
    """
    df = pd.read_excel(filepath, engine="openpyxl")
    return df

if __name__ == "__main__":
    df = read_customers_excel()
    print(f"Read {len(df)} rows from customers.xlsx")
    print(df.dtypes)
    print(df.head())