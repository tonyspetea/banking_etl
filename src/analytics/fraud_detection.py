import pandas as pd
import sys
sys.path.append("src")
sys.path.append(".")

from config.config import DB_CONFIG
import pymysql


def load_transactions_from_db():
    conn = pymysql.connect(**DB_CONFIG)
    df = pd.read_sql("SELECT * FROM transactions WHERE is_orphaned = FALSE", conn)
    conn.close()
    return df


def flag_amount_outliers(df, mad_threshold=3.5):
    """
    Flags transactions unusually large relative to that account's
    typical amount — using MEDIAN and MAD instead of mean/std,
    since mean/std get distorted by the very outliers we're trying
    to detect (a single huge transaction inflates its own baseline).
    """
    def account_mad_stats(group):
        median = group["amount"].median()
        mad = (group["amount"] - median).abs().median()
        return pd.Series({"acc_median": median, "acc_mad": mad})

    account_stats = df.groupby("account_id").apply(account_mad_stats, include_groups=False).reset_index()
    df = df.merge(account_stats, on="account_id", how="left")

    # avoid divide-by-zero when MAD is 0 (very few transactions, all identical)
    df["acc_mad"] = df["acc_mad"].replace(0, 1)

    df["robust_z"] = 0.6745 * (df["amount"] - df["acc_median"]) / df["acc_mad"]
    df["is_amount_outlier"] = df["robust_z"] > mad_threshold

    print(f"Flagged {df['is_amount_outlier'].sum()} amount outlier(s)")
    return df

def flag_velocity_outliers(df, min_transactions=3):
    """
    Flags accounts with an unusually high number of transactions
    on a single day, relative to that account's own typical daily volume.
    """
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])

    # count transactions per account per day
    daily_counts = df.groupby(["account_id", "transaction_date"]).size().reset_index(name="daily_count")

    # flag any single day where an account had more than min_transactions in one day
    flagged_days = daily_counts[daily_counts["daily_count"] >= min_transactions]

    print(f"Flagged {len(flagged_days)} account-day(s) with high transaction velocity")
    return flagged_days

if __name__ == "__main__":
    df = load_transactions_from_db()
    print(f"Loaded {len(df)} clean transactions from database")

    df = flag_amount_outliers(df)
    print("\nSample flagged outliers:")
    print(df[df["is_amount_outlier"]][["transaction_id", "account_id", "amount", "acc_median", "robust_z"]].head(10))

    velocity_flags = flag_velocity_outliers(df)
    print("\nHigh-velocity account-days:")
    print(velocity_flags)