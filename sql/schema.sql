-- Banking ETL schema (MySQL). All data is synthetic.
-- No foreign keys on purpose: orphaned records are flagged (is_orphaned), not rejected.

CREATE DATABASE IF NOT EXISTS banking_etl
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE banking_etl;

CREATE TABLE IF NOT EXISTS customers (
    customer_id       VARCHAR(20)  PRIMARY KEY,
    full_name         VARCHAR(150),
    email             VARCHAR(150),
    phone             VARCHAR(30),
    date_of_birth     DATE,
    registration_date DATE
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id   VARCHAR(20)   PRIMARY KEY,
    customer_id  VARCHAR(20),
    account_type VARCHAR(30),
    balance      DECIMAL(15,2),
    opened_date  DATE,
    status       VARCHAR(20),
    is_orphaned  BOOLEAN DEFAULT FALSE,
    INDEX idx_accounts_customer (customer_id)
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id   VARCHAR(20)   PRIMARY KEY,
    account_id       VARCHAR(20),
    transaction_type VARCHAR(30),
    amount           DECIMAL(15,2),
    transaction_date DATE,
    description      VARCHAR(255),
    is_orphaned      BOOLEAN DEFAULT FALSE,
    INDEX idx_transactions_account (account_id)
);
