#!/usr/bin/env python3
"""Python implementation of the BOOKFORUM COBOL transaction program."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
INPUT = ROOT / "src" / "INPUT.DAT"
ACCOUNT_SIZE = 34
BOOK_SIZE = 28
TRANSACTION_SIZE = 22


def records(path: Path, size: int) -> list[bytearray]:
    """Read fixed-width sequential records, tolerating a short final record."""
    content = path.read_bytes()
    # GnuCOBOL sequential files can contain line-delimited records as well as
    # the fixed-width, delimiter-free files shipped with this task.
    if b"\n" in content or b"\r" in content:
        chunks = content.splitlines()
        return [bytearray(row[:size].ljust(size, b" ")) for row in chunks if row]
    return [bytearray(content[i:i + size].ljust(size, b" "))
            for i in range(0, len(content), size)]


def write_records(path: Path, rows: list[bytearray]) -> None:
    path.write_bytes(b"".join(rows))


def main() -> None:
    raw_input = INPUT.read_bytes()
    if not raw_input:
        print("Error: Input file is empty")
        return
    # INPUT-RECORD is 18 bytes: short records are space-padded by COBOL.
    row = raw_input.splitlines()[0] if (b"\n" in raw_input or b"\r" in raw_input) else raw_input
    row = row[:18].ljust(18, b" ")
    buyer, seller, book = row[:4], row[4:8], row[8:12]
    try:
        amount = int(row[12:18].decode("ascii").strip() or "0")
    except ValueError:
        amount = 0

    accounts_path = DATA / "ACCOUNTS.DAT"
    books_path = DATA / "BOOKS.DAT"
    transactions_path = DATA / "TRANSACTIONS.DAT"
    accounts = records(accounts_path, ACCOUNT_SIZE)
    books = records(books_path, BOOK_SIZE)

    buyer_found = any(bytes(r[:4]) == buyer for r in accounts)
    seller_found = any(bytes(r[:4]) == seller for r in accounts)
    book_rows = [r for r in books if bytes(r[:4]) == book]
    book_found = bool(book_rows)
    valid_owner = any(bytes(r[24:28]) == seller for r in book_rows)

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    # Each matching record is rewritten after each applicable operation.
    for account in accounts:
        if bytes(account[:4]) == buyer:
            balance = int(account[24:34].decode("ascii") or "0") - amount
            account[24:34] = f"{balance:010d}".encode("ascii")[-10:]
        if bytes(account[:4]) == seller:
            balance = int(account[24:34].decode("ascii") or "0") + amount
            account[24:34] = f"{balance:010d}".encode("ascii")[-10:]
    write_records(accounts_path, accounts)

    for book_record in books:
        if bytes(book_record[:4]) == book:
            book_record[24:28] = buyer
    write_records(books_path, books)

    transaction = bytearray(TRANSACTION_SIZE)
    transaction[:4] = book
    transaction[4:14] = f"{amount:010d}".encode("ascii")[-10:]
    transaction[14:18] = seller
    transaction[18:22] = buyer
    with transactions_path.open("ab") as output:
        output.write(transaction)
    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
