import pdfplumber
import pandas as pd
import os
import re

def read_statement_pdf(filepath):
    """
    Extract one statement PDF into a DataFrame of its transactions,
    tagged with the account_id pulled from the header.
    """
    with pdfplumber.open(filepath) as pdf:
        page = pdf.pages[0]
        text = page.extract_text()
        table = page.extract_table()

    # pull account_id out of the header text, e.g. "Account ID: ACC00002"
    match = re.search(r"Account ID:\s*(\S+)", text)
    account_id = match.group(1) if match else None

    header, *rows = table
    df = pd.DataFrame(rows, columns=header)
    df["account_id"] = account_id
    return df

def read_all_statements(statements_dir="data/raw/statements"):
    all_dfs = []
    for filename in os.listdir(statements_dir):
        if filename.endswith(".pdf"):
            filepath = os.path.join(statements_dir, filename)
            df = read_statement_pdf(filepath)
            all_dfs.append(df)
    return pd.concat(all_dfs, ignore_index=True)

if __name__ == "__main__":
    df = read_all_statements()
    print(f"Read {len(df)} transaction rows from 10 statement PDFs")
    print(df.dtypes)
    print(df.head(10))