from faker import Faker
import pandas as pd
import random

fake = Faker()
Faker.seed(42)  # reproducible fake data — same output every run
random.seed(42)

def generate_customers(n=200):
    customers = []
    for i in range(1, n + 1):
        customer_id = f"CUST{i:05d}"
        name = fake.name()

        # inject messiness: inconsistent casing/spacing on ~15% of names
        if random.random() < 0.15:
            name = name.upper() if random.random() < 0.5 else f"  {name.lower()}  "

        # inject messiness: missing phone on ~10% of rows
        phone = fake.phone_number() if random.random() > 0.10 else None

        customers.append({
            "customer_id": customer_id,
            "full_name": name,
            "email": fake.email(),
            "phone": phone,
            "date_of_birth": fake.date_of_birth(minimum_age=18, maximum_age=85),
            "registration_date": fake.date_between(start_date="-5y", end_date="today"),
        })
    return pd.DataFrame(customers)

if __name__ == "__main__":
    df_customers = generate_customers(200)
    df_customers.to_excel("data/raw/customers.xlsx", index=False)
    print(f"Generated {len(df_customers)} customers")
    print(df_customers.head())
def generate_accounts(customer_ids, n=350):
    account_types = ["Savings", "Current", "Loan", "Fixed Deposit"]
    accounts = []
    for i in range(1, n + 1):
        account_id = f"ACC{i:05d}"

        # pick a random existing customer — this creates the one-to-many relationship
        customer_id = random.choice(customer_ids)

        # inject messiness: ~5% of accounts reference a customer_id that doesn't exist
        # (simulates orphaned/broken records from bad upstream data)
        if random.random() < 0.05:
            customer_id = f"CUST{random.randint(9000, 9999):05d}"  # fake, non-existent ID

        accounts.append({
            "account_id": account_id,
            "customer_id": customer_id,
            "account_type": random.choice(account_types),
            "balance": round(random.uniform(100, 500000), 2),
            "opened_date": fake.date_between(start_date="-5y", end_date="today").isoformat(),
            "status": random.choices(["active", "dormant", "closed"], weights=[0.8, 0.15, 0.05])[0],
        })
    return accounts

if __name__ == "__main__":
    df_customers = generate_customers(200)
    df_customers.to_excel("data/raw/customers.xlsx", index=False)
    print(f"Generated {len(df_customers)} customers")

    accounts = generate_accounts(df_customers["customer_id"].tolist(), n=350)
    import json
    with open("data/raw/accounts.json", "w") as f:
        json.dump(accounts, f, indent=2)
    print(f"Generated {len(accounts)} accounts")
def generate_transactions(account_ids, n=2000):
    transaction_types = ["deposit", "withdrawal", "transfer", "payment", "fee"]
    descriptions = [
        "ATM Withdrawal", "Salary Payment", "Online Purchase", "Utility Bill",
        "Transfer to Savings", "POS Payment", "Loan Repayment", "Mobile Money Transfer",
    ]

    transactions = []
    for i in range(1, n + 1):
        transaction_id = f"TXN{i:06d}"
        account_id = random.choice(account_ids)

        # inject messiness: ~4% reference a non-existent account_id
        if random.random() < 0.04:
            account_id = f"ACC{random.randint(9000, 9999):05d}"

        amount = round(random.uniform(50, 100000), 2)

        # inject messiness: inconsistent date formats across rows
        date_obj = fake.date_between(start_date="-2y", end_date="today")
        date_format_choice = random.random()
        if date_format_choice < 0.34:
            txn_date = date_obj.strftime("%Y-%m-%d")       # 2025-01-15
        elif date_format_choice < 0.67:
            txn_date = date_obj.strftime("%d/%m/%Y")       # 15/01/2025
        else:
            txn_date = date_obj.strftime("%d-%b-%Y")       # 15-Jan-2025

        description = random.choice(descriptions)
        # inject messiness: inconsistent casing/spacing on ~15% of descriptions
        if random.random() < 0.15:
            description = description.upper() if random.random() < 0.5 else f"  {description.lower()}  "

        # inject messiness: ~8% missing description
        if random.random() < 0.08:
            description = None

        transactions.append({
            "transaction_id": transaction_id,
            "account_id": account_id,
            "transaction_type": random.choice(transaction_types),
            "amount": amount,
            "transaction_date": txn_date,
            "description": description,
        })
    # inject deliberate large-amount outliers, to validate fraud detection later
    n_outliers = 5
    outlier_indices = random.sample(range(len(transactions)), n_outliers)
    for idx in outlier_indices:
        transactions[idx]["amount"] = round(random.uniform(500000, 900000), 2)
        transactions[idx]["description"] = "Large Transfer"
    print(f"Injected {n_outliers} deliberate amount outliers")

    # inject messiness: duplicate ~3% of rows (exact copies, simulating a re-processed batch)
    n_duplicates = int(len(transactions) * 0.03)
    duplicates = random.sample(transactions, n_duplicates)
    transactions.extend(duplicates)

    random.shuffle(transactions)
    return transactions
if __name__ == "__main__":
    df_customers = generate_customers(200)
    df_customers.to_excel("data/raw/customers.xlsx", index=False)
    print(f"Generated {len(df_customers)} customers")

    accounts = generate_accounts(df_customers["customer_id"].tolist(), n=350)
    import json
    with open("data/raw/accounts.json", "w") as f:
        json.dump(accounts, f, indent=2)
    print(f"Generated {len(accounts)} accounts")

    account_ids = [a["account_id"] for a in accounts]
    transactions = generate_transactions(account_ids, n=2000)
    df_transactions = pd.DataFrame(transactions)
    df_transactions.to_csv("data/raw/transactions.csv", index=False)
    print(f"Generated {len(df_transactions)} transactions (including duplicates)")

from fpdf import FPDF

def generate_statement_pdf(account_id, customer_name, transactions_for_account, output_path):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "DTB Bank - Account Statement",new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.set_font("Helvetica", "", 11)
    pdf.ln(5)
    pdf.cell(0, 8, f"Account ID: {account_id}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.cell(0, 8, f"Account Holder: {customer_name}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.cell(0, 8, f"Statement Period: Last 90 days", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(5)

    # table header
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(40, 8, "Date", border=1)
    pdf.cell(40, 8, "Type", border=1)
    pdf.cell(40, 8, "Amount", border=1)
    pdf.cell(70, 8, "Description", border=1, new_x="LMARGIN", new_y="NEXT", align="C")

    # table rows
    pdf.set_font("Helvetica", "", 9)
    for txn in transactions_for_account:
        pdf.cell(40, 8, str(txn["transaction_date"]), border=1)
        pdf.cell(40, 8, txn["transaction_type"], border=1)
        pdf.cell(40, 8, f"{txn['amount']:.2f}", border=1)
        desc = txn["description"] or "N/A"
        pdf.cell(70, 8, desc[:35], border=1, new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.output(output_path)
if __name__ == "__main__":
    df_customers = generate_customers(200)
    df_customers.to_excel("data/raw/customers.xlsx", index=False)
    print(f"Generated {len(df_customers)} customers")

    accounts = generate_accounts(df_customers["customer_id"].tolist(), n=350)
    import json
    with open("data/raw/accounts.json", "w") as f:
        json.dump(accounts, f, indent=2)
    print(f"Generated {len(accounts)} accounts")

    account_ids = [a["account_id"] for a in accounts]
    transactions = generate_transactions(account_ids, n=2000)
    df_transactions = pd.DataFrame(transactions)
    df_transactions.to_csv("data/raw/transactions.csv", index=False)
    print(f"Generated {len(df_transactions)} transactions (including duplicates)")

    # --- Statement generation ---
    import os
    os.makedirs("data/raw/statements", exist_ok=True)

    # build a lookup: customer_id -> full_name
    customer_lookup = dict(zip(df_customers["customer_id"], df_customers["full_name"]))

    # pick 10 accounts that have a VALID customer_id (skip the orphaned ones on purpose)
    valid_accounts = [a for a in accounts if a["customer_id"] in customer_lookup]
    sample_accounts = random.sample(valid_accounts, 10)

    for acc in sample_accounts:
        acc_id = acc["account_id"]
        cust_name = customer_lookup[acc["customer_id"]]
        acc_transactions = [t for t in transactions if t["account_id"] == acc_id]

        output_path = f"data/raw/statements/statement_{acc_id}.pdf"
        generate_statement_pdf(acc_id, cust_name, acc_transactions, output_path)

    print(f"Generated 10 statement PDFs in data/raw/statements/")