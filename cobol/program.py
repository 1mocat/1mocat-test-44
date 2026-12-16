#!/usr/bin/env python3
"""Re-implementation of cobol/src/program.cbl in Python.

Performs the same book purchase transaction logic:
reads input, validates buyer/seller/book, updates balances and ownership,
and appends a transaction record if valid.
"""
import os

# Paths relative to this script's directory (cobol/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_PATH = os.path.join(BASE_DIR, "src", "INPUT.DAT")
ACCOUNTS_PATH = os.path.join(BASE_DIR, "data", "ACCOUNTS.DAT")
BOOKS_PATH = os.path.join(BASE_DIR, "data", "BOOKS.DAT")
TRANSACTIONS_PATH = os.path.join(BASE_DIR, "data", "TRANSACTIONS.DAT")

ACCOUNT_REC_LEN = 34
BOOK_REC_LEN = 28
TRANS_REC_LEN = 22
INPUT_REC_LEN = 22


def read_fixed_records(path: str, rec_len: int) -> list[bytes]:
    """Read a sequential file of fixed-length records. Pad short final record if needed."""
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        data = f.read()
    records = []
    for i in range(0, len(data), rec_len):
        chunk = data[i:i + rec_len]
        if len(chunk) < rec_len:
            chunk = chunk.ljust(rec_len, b" ")
        records.append(chunk)
    return records


def write_fixed_records(path: str, records: list[bytes]) -> None:
    """Write concatenated fixed-length records (no record separators)."""
    with open(path, "wb") as f:
        for rec in records:
            f.write(rec)


def parse_input() -> tuple[str, str, str, int] | None:
    """Read and parse the single input record. Returns None on empty/invalid."""
    if not os.path.exists(INPUT_PATH):
        print("Error: Input file is empty")
        return None
    with open(INPUT_PATH, "rb") as f:
        data = f.read()
    if not data:
        print("Error: Input file is empty")
        return None
    # Pad to expected length with spaces (common COBOL behavior for short records)
    if len(data) < INPUT_REC_LEN:
        data = data.ljust(INPUT_REC_LEN, b" ")
    elif len(data) > INPUT_REC_LEN:
        data = data[:INPUT_REC_LEN]
    buyer = data[0:4].decode("ascii", errors="replace").rstrip()
    seller = data[4:8].decode("ascii", errors="replace").rstrip()
    book = data[8:12].decode("ascii", errors="replace").rstrip()
    amount_raw = data[12:22].decode("ascii", errors="replace").strip()
    try:
        amount = int(amount_raw) if amount_raw else 0
    except ValueError:
        amount = 0
    return buyer, seller, book, amount


def main() -> None:
    parsed = parse_input()
    if parsed is None:
        return
    buyer_id, seller_id, book_id, amount = parsed

    # Load accounts
    account_recs = read_fixed_records(ACCOUNTS_PATH, ACCOUNT_REC_LEN)
    accounts = []
    buyer_found = False
    seller_found = False
    for rec in account_recs:
        acc_id = rec[0:4].decode("ascii", errors="replace")
        name = rec[4:24]
        bal_raw = rec[24:34].decode("ascii", errors="replace").strip()
        try:
            balance = int(bal_raw) if bal_raw else 0
        except ValueError:
            balance = 0
        accounts.append({"id": acc_id, "name": name, "balance": balance, "raw": rec})
        if acc_id == buyer_id:
            buyer_found = True
        if acc_id == seller_id:
            seller_found = True

    # Load books
    book_recs = read_fixed_records(BOOKS_PATH, BOOK_REC_LEN)
    books = []
    book_found = False
    valid_owner = False
    for rec in book_recs:
        b_id = rec[0:4].decode("ascii", errors="replace")
        title = rec[4:24]
        owner = rec[24:28].decode("ascii", errors="replace")
        books.append({"id": b_id, "title": title, "owner": owner, "raw": rec})
        if b_id == book_id:
            book_found = True
            if owner == seller_id:
                valid_owner = True

    # Validation (matches COBOL: all must be true)
    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    # Process transaction
    # Update accounts
    for acc in accounts:
        if acc["id"] == buyer_id:
            acc["balance"] -= amount
        if acc["id"] == seller_id:
            acc["balance"] += amount
    # Rewrite accounts
    new_account_recs = []
    for acc in accounts:
        bal_str = f"{acc['balance']:010d}"
        rec = acc["id"].encode("ascii").ljust(4) + acc["name"] + bal_str.encode("ascii")
        new_account_recs.append(rec)
    write_fixed_records(ACCOUNTS_PATH, new_account_recs)

    # Update book owner
    for bk in books:
        if bk["id"] == book_id:
            bk["owner"] = buyer_id
    new_book_recs = []
    for bk in books:
        rec = bk["id"].encode("ascii").ljust(4) + bk["title"] + bk["owner"].encode("ascii").ljust(4)
        new_book_recs.append(rec)
    write_fixed_records(BOOKS_PATH, new_book_recs)

    # Append transaction
    trans_recs = read_fixed_records(TRANSACTIONS_PATH, TRANS_REC_LEN)
    amount_str = f"{amount:010d}"
    new_trans = (
        book_id.encode("ascii").ljust(4)
        + amount_str.encode("ascii")
        + seller_id.encode("ascii").ljust(4)
        + buyer_id.encode("ascii").ljust(4)
    )
    trans_recs.append(new_trans)
    write_fixed_records(TRANSACTIONS_PATH, trans_recs)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
