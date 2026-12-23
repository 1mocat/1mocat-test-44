#!/usr/bin/env python3
"""Apply the transaction described by ``src/INPUT.DAT`` to the data files.

Run this script from the ``cobol`` directory, matching the working directory
expected by ``src/program.cbl``.
"""

from __future__ import annotations

from pathlib import Path


ACCOUNT_WIDTH = 34
BOOK_WIDTH = 28
TRANSACTION_WIDTH = 22


def read_records(path: Path, width: int) -> list[bytes]:
    """Read fixed-width sequential records without adding line separators."""
    contents = path.read_bytes()
    if len(contents) % width:
        raise ValueError(f"{path} does not contain complete {width}-byte records")
    return [contents[offset : offset + width] for offset in range(0, len(contents), width)]


def write_records(path: Path, records: list[bytes]) -> None:
    path.write_bytes(b"".join(records))


def main() -> None:
    input_contents = Path("src/INPUT.DAT").read_bytes()
    if not input_contents:
        print("Error: Input file is empty")
        return

    # The supplied fixture stores the amount as unpadded digits, so accept
    # the short final numeric field while retaining the COBOL field offsets.
    input_record = input_contents[:22].ljust(22, b" ")
    buyer_id = input_record[0:4]
    seller_id = input_record[4:8]
    book_id = input_record[8:12]
    amount_field = input_record[12:22].strip()
    if not amount_field.isdigit():
        raise ValueError("src/INPUT.DAT contains an invalid transaction amount")
    amount = int(amount_field)

    accounts_path = Path("data/ACCOUNTS.DAT")
    books_path = Path("data/BOOKS.DAT")
    transactions_path = Path("data/TRANSACTIONS.DAT")

    accounts = read_records(accounts_path, ACCOUNT_WIDTH)
    buyer_found = any(record[0:4] == buyer_id for record in accounts)
    seller_found = any(record[0:4] == seller_id for record in accounts)

    books = read_records(books_path, BOOK_WIDTH)
    book_found = any(record[0:4] == book_id for record in books)
    valid_owner = any(
        record[0:4] == book_id and record[24:28] == seller_id for record in books
    )

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    updated_accounts: list[bytes] = []
    for record in accounts:
        account_id = record[0:4]
        balance = int(record[24:34])
        if account_id == buyer_id:
            balance -= amount
        if account_id == seller_id:
            balance += amount
        updated_accounts.append(record[0:24] + f"{balance:010d}".encode("ascii"))
    write_records(accounts_path, updated_accounts)

    updated_books = [
        (record[0:24] + buyer_id) if record[0:4] == book_id else record
        for record in books
    ]
    write_records(books_path, updated_books)

    transaction = book_id + f"{amount:010d}".encode("ascii") + seller_id + buyer_id
    with transactions_path.open("ab") as transactions_file:
        transactions_file.write(transaction)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
