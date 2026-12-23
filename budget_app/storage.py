import json
import os
import shutil
from collections.abc import Iterable, Iterator
from pathlib import Path

from .models import Transaction

DEFAULT_CATEGORIES = ["food", "transport", "rent", "salary", "etc"]


class JsonlFile:
    def __init__(self, data_dir: str, name: str) -> None:
        self.path = Path(data_dir) / name
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def read(self) -> Iterator[dict]:
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)

    def append(self, row: dict) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def rewrite(self, rows: Iterable[dict]) -> None:
        temp = self.path.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        shutil.copy2(self.path, self.path.with_name(self.path.name + ".bak"))
        os.replace(temp, self.path)


class TransactionRepository:
    def __init__(self, data_dir: str) -> None:
        self.file = JsonlFile(data_dir, "transactions.jsonl")

    def iter_all(self) -> Iterator[Transaction]:
        for row in self.file.read():
            yield Transaction.from_dict(row)

    def next_id(self) -> str:
        last = max((int(t.id[3:]) for t in self.iter_all()), default=0)
        return f"TX-{last + 1:06d}"

    def add(self, tx: Transaction) -> None:
        self.file.append(tx.to_dict())

    def save_all(self, items: Iterable[Transaction]) -> None:
        self.file.rewrite(t.to_dict() for t in items)


class CategoryStore:
    def __init__(self, data_dir: str) -> None:
        self.file = JsonlFile(data_dir, "categories.jsonl")
        if not self.load():
            self.save(DEFAULT_CATEGORIES)

    def load(self) -> list[str]:
        return [row["name"] for row in self.file.read()]

    def save(self, names: list[str]) -> None:
        self.file.rewrite({"name": name} for name in names)


class BudgetStore:
    def __init__(self, data_dir: str) -> None:
        self.file = JsonlFile(data_dir, "budgets.jsonl")

    def get(self, month: str) -> int | None:
        for row in self.file.read():
            if row["month"] == month:
                return row["amount"]
        return None

    def set(self, month: str, amount: int) -> None:
        rows = [r for r in self.file.read() if r["month"] != month]
        rows.append({"month": month, "amount": amount})
        self.file.rewrite(rows)