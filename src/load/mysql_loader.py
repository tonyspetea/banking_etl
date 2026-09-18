import pandas as pd
import pymysql
import sys
sys.path.append(".")
sys.path.append("src")
from logger_setup import setup_logger
logger = setup_logger()
from config.config import DB_CONFIG
from extract.csv_reader import read_transactions_csv
from extract.excel_reader import read_customers_excel
from extract.json_reader import read_accounts_json
from transform.transform import (
    parse_mixed_date, remove_duplicate_transactions, clean_text_field,
    handle_missing_phone, handle_missing_description,
    flag_orphaned_accounts, flag_orphaned_transactions
)


def load_customers(conn, df_cust):
    cursor = conn.cursor()
    success_count = 0
    fail_count = 0

    for _, row in df_cust.iterrows():
        try:
            cursor.execute("""
                INSERT INTO customers (customer_id, full_name, email, phone, date_of_birth, registration_date)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                row["customer_id"], row["full_name"], row["email"], row["phone"],
                row["date_of_birth"].date(), row["registration_date"].date()
            ))
            success_count += 1
        except pymysql.err.IntegrityError as e:
            logger.warning(f"Skipped duplicate customer {row['customer_id']}: {e}")
            fail_count += 1
        except Exception as e:
            logger.error(f"Unexpected error loading customer {row['customer_id']}: {e}")
            fail_count += 1

    conn.commit()
    logger.info(f"Loaded {success_count} customers ({fail_count} skipped)")

def load_accounts(conn, df_acc):
    cursor = conn.cursor()
    success_count = 0
    fail_count = 0

    for _, row in df_acc.iterrows():
        try:
            cursor.execute("""
                INSERT INTO accounts (account_id, customer_id, account_type, balance, opened_date, status, is_orphaned)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                row["account_id"], row["customer_id"], row["account_type"],
                row["balance"], row["opened_date"], row["status"], bool(row["is_orphaned"])
            ))
            success_count += 1
        except pymysql.err.IntegrityError as e:
            logger.warning(f"Skipped duplicate account {row['account_id']}: {e}")
            fail_count += 1
        except Exception as e:
            logger.error(f"Unexpected error loading account {row['account_id']}: {e}")
            fail_count += 1

    conn.commit()
    logger.info(f"Loaded {success_count} accounts ({fail_count} skipped)")

def load_transactions(conn, df_txn):
    cursor = conn.cursor()
    success_count = 0
    fail_count = 0

    for _, row in df_txn.iterrows():
        try:
            cursor.execute("""
                INSERT INTO transactions (transaction_id, account_id, transaction_type, amount, transaction_date, description, is_orphaned)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                row["transaction_id"], row["account_id"], row["transaction_type"],
                row["amount"], row["transaction_date_parsed"].date(), row["description"], bool(row["is_orphaned"])
            ))
            success_count += 1
        except pymysql.err.IntegrityError as e:
            logger.warning(f"Skipped duplicate transaction {row['transaction_id']}: {e}")
            fail_count += 1
        except Exception as e:
            logger.error(f"Unexpected error loading transaction {row['transaction_id']}: {e}")
            fail_count += 1

    conn.commit()
    logger.info(f"Loaded {success_count} transactions ({fail_count} skipped)")


if __name__ == "__main__":
    # Rebuild the cleaned dataframes (same steps as transform.py)
    df_txn = read_transactions_csv()
    df_txn["transaction_date_parsed"] = df_txn["transaction_date"].apply(parse_mixed_date)
    df_txn = remove_duplicate_transactions(df_txn)
    df_txn["description"] = df_txn["description"].apply(clean_text_field)
    df_txn = handle_missing_description(df_txn)

    df_cust = read_customers_excel()
    df_cust["full_name"] = df_cust["full_name"].apply(clean_text_field)
    df_cust = handle_missing_phone(df_cust)

    df_acc = read_accounts_json()
    valid_customer_ids = df_cust["customer_id"].tolist()
    df_acc = flag_orphaned_accounts(df_acc, valid_customer_ids)

    valid_account_ids = df_acc["account_id"].tolist()
    df_txn = flag_orphaned_transactions(df_txn, valid_account_ids)

    # Connect and load, in dependency order
    conn = pymysql.connect(**DB_CONFIG)
    load_customers(conn, df_cust)
    load_accounts(conn, df_acc)
    load_transactions(conn, df_txn)
    conn.close()