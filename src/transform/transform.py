import pandas as pd
from datetime import datetime
import sys
sys.path.append("src")

from extract.csv_reader import read_transactions_csv
from extract.excel_reader import read_customers_excel
from extract.json_reader import read_accounts_json


def parse_mixed_date(date_str):
    """
    Try parsing a date string against several known formats.
    Returns a proper datetime, or None if nothing matches.
    """
    if pd.isna(date_str):
        return None

    known_formats = [
        "%Y-%m-%d",    # 2025-01-15
        "%d/%m/%Y",    # 15/01/2025
        "%d-%b-%Y",    # 15-Jan-2025
    ]

    for fmt in known_formats:
        try:
            return datetime.strptime(str(date_str), fmt)
        except ValueError:
            continue

    print(f"WARNING: could not parse date: {date_str}")
    return None


def remove_duplicate_transactions(df):
    """
    A duplicate is defined as a repeated transaction_id —
    not just rows that look similar, since two genuinely
    different transactions can have identical amount/date/description.
    """
    before = len(df)
    df_deduped = df.drop_duplicates(subset="transaction_id", keep="first")
    print(f"Removed {before - len(df_deduped)} duplicate transaction(s)")
    return df_deduped


def clean_text_field(value):
    """
    Standardizes a text field: strips leading/trailing whitespace,
    then converts to Title Case for consistent, readable output.
    """
    if pd.isna(value):
        return value
    return str(value).strip().title()


def handle_missing_phone(df):
    df["phone"] = df["phone"].fillna("Not Provided")
    return df


def handle_missing_description(df):
    df["description"] = df["description"].fillna("Unspecified")
    return df


def flag_orphaned_accounts(df_accounts, valid_customer_ids):
    """
    Flags accounts whose customer_id doesn't exist in the customer master data.
    Not deleted — marked for investigation, since an orphaned account could
    indicate data corruption, a sync failure, or fraud.
    """
    df_accounts["is_orphaned"] = ~df_accounts["customer_id"].isin(valid_customer_ids)
    print(f"Flagged {df_accounts['is_orphaned'].sum()} orphaned account(s) for investigation")
    return df_accounts


def flag_orphaned_transactions(df_transactions, valid_account_ids):
    """
    Flags transactions whose account_id doesn't exist in the accounts data.
    Same reasoning as orphaned accounts — kept, not deleted.
    """
    df_transactions["is_orphaned"] = ~df_transactions["account_id"].isin(valid_account_ids)
    print(f"Flagged {df_transactions['is_orphaned'].sum()} orphaned transaction(s) for investigation")
    return df_transactions

def join_datasets(df_txn, df_acc, df_cust):
    """
    Joins transactions -> accounts -> customers using LEFT joins,
    so orphaned records (flagged in Phase 7) are preserved in the
    output rather than silently dropped, as an inner join would do.
    """
    merged = df_txn.merge(
        df_acc,
        on="account_id",
        how="left",
        suffixes=("_txn", "_acc")
    )
    merged = merged.merge(
        df_cust,
        on="customer_id",
        how="left",
        suffixes=("", "_cust")
    )
    return merged
def add_link_status(df_joined):
    """
    Classifies each row by how far its foreign-key chain resolves:
    - 'fully_linked': transaction -> account -> customer all resolve
    - 'account_orphaned': transaction has an account, but that account has no valid customer
    - 'transaction_orphaned': transaction has no matching account at all
    This makes cascading orphan issues visible, rather than lumping
    them into one undifferentiated "missing customer" count.
    """
    def classify(row):
        if row["is_orphaned_txn"]:
            return "transaction_orphaned"
        elif row["is_orphaned_acc"]:
            return "account_orphaned"
        else:
            return "fully_linked"

    df_joined["link_status"] = df_joined.apply(classify, axis=1)
    print("\nLink status breakdown:")
    print(df_joined["link_status"].value_counts())
    return df_joined

if __name__ == "__main__":
    # --- Transactions ---
    df_txn = read_transactions_csv()
    df_txn["transaction_date_parsed"] = df_txn["transaction_date"].apply(parse_mixed_date)
    df_txn = remove_duplicate_transactions(df_txn)
    df_txn["description"] = df_txn["description"].apply(clean_text_field)
    df_txn = handle_missing_description(df_txn)

    # --- Customers ---
    df_cust = read_customers_excel()
    df_cust["full_name"] = df_cust["full_name"].apply(clean_text_field)
    df_cust = handle_missing_phone(df_cust)

    # --- Accounts ---
    df_acc = read_accounts_json()
    valid_customer_ids = df_cust["customer_id"].tolist()
    df_acc = flag_orphaned_accounts(df_acc, valid_customer_ids)

    print("\nOrphaned accounts:")
    print(df_acc[df_acc["is_orphaned"]][["account_id", "customer_id"]])

    # --- Flag orphaned transactions ---
    valid_account_ids = df_acc["account_id"].tolist()
    df_txn = flag_orphaned_transactions(df_txn, valid_account_ids)

    print("\nOrphaned transactions:")
    print(df_txn[df_txn["is_orphaned"]][["transaction_id", "account_id"]].head(10))

    # --- Join everything ---
    df_joined = join_datasets(df_txn, df_acc, df_cust)
    print(f"\nJoined dataset: {len(df_joined)} rows")
    print(f"Rows with no matching account: {df_joined['account_type'].isna().sum()}")
    print(f"Rows with no matching customer: {df_joined['full_name'].isna().sum()}")

        # --- Classify link status ---
    df_joined = add_link_status(df_joined)
    df_joined.to_csv("data/processed/joined_transactions.csv", index=False)
    print(f"\nSaved joined dataset to data/processed/joined_transactions.csv")