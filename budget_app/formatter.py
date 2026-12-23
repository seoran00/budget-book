from unicodedata import east_asian_width

from .models import Transaction


def width(text: str) -> int:
    return sum(2 if east_asian_width(c) in ("W", "F") else 1 for c in text)


def pad(text: str, size: int) -> str:
    return text + " " * max(size - width(text), 0)


def format_tx(tx: Transaction) -> str:
    return " | ".join([
        tx.id,
        tx.date,
        pad(tx.type, 7),
        pad(tx.category, 10),
        f"{tx.amount:>12,}",
        pad(tx.memo, 12),
        ",".join(tx.tags),
    ])