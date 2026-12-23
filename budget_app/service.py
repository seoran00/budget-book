from .models import Transaction, validate_amount, validate_date, validate_type
from .storage import BudgetStore, CategoryStore, TransactionRepository

from collections.abc import Iterable, Iterator


def filter_transactions(
    items: Iterable[Transaction], start: str | None = None,
    end: str | None = None, category: str | None = None,
    type_: str | None = None, q: str | None = None,
    tag: str | None = None,
) -> Iterator[Transaction]:
    for tx in items:
        if start and tx.date < validate_date(start):
            continue
        if end and tx.date > validate_date(end):
            continue
        if category and tx.category != category:
            continue
        if type_ and tx.type != validate_type(type_):
            continue
        if q and q not in tx.memo:
            continue
        if tag and tag not in tx.tags:
            continue
        yield tx

class BudgetService:
    def __init__(self, data_dir: str) -> None:
        self.transactions = TransactionRepository(data_dir)
        self.categories = CategoryStore(data_dir)
        self.budgets = BudgetStore(data_dir)

    def list_categories(self) -> list[str]:
        return self.categories.load()

    def add_category(self, name: str) -> None:
        names = self.categories.load()
        if not name:
            raise ValueError("카테고리명이 비어 있습니다.")
        if name in names:
            raise ValueError("이미 있는 카테고리입니다.")
        self.categories.save(names + [name])

    def remove_category(self, name: str) -> None:
        names = self.categories.load()
        if name not in names:
            raise ValueError("없는 카테고리입니다.")
        if any(t.category == name for t in self.transactions.iter_all()):
            raise ValueError("사용 중인 카테고리는 삭제할 수 없습니다.")
        if len(names) == 1:
            raise ValueError("마지막 카테고리는 삭제할 수 없습니다.")
        self.categories.save([n for n in names if n != name])

    def check_category(self, name: str) -> str:
        names = self.list_categories()
        if name not in names:
            raise ValueError(f"없는 카테고리입니다. 사용 가능: {', '.join(names)}")
        return name

    def add_transaction(self, date: str, type_: str, category: str,
                        amount: str, memo: str, tags: str) -> Transaction:
        tx = Transaction(
            id=self.transactions.next_id(),
            type=validate_type(type_),
            date=validate_date(date),
            amount=validate_amount(amount),
            category=self.check_category(category),
            memo=memo,
            tags=[t.strip() for t in tags.split(",") if t.strip()],
        )
        self.transactions.add(tx)
        return tx

    

def update_transaction(service: BudgetService, tx_id: str,
                       changes: dict[str, str | None]) -> None:
    repo = service.transactions
    target = next((t for t in repo.iter_all() if t.id == tx_id), None)
    if target is None:
        raise ValueError(f"없는 데이터입니다: {tx_id}")

    checks = {
        "date": validate_date,
        "type": validate_type,
        "amount": validate_amount,
        "category": service.check_category,
        "memo": str,
        "tags": lambda v: [t.strip() for t in v.split(",") if t.strip()],
    }
    new_values = {k: v for k, v in changes.items() if v is not None}
    if not new_values:
        raise ValueError("수정할 항목을 하나 이상 입력하세요.")
    for key, value in new_values.items():
        setattr(target, key, checks[key](value))

    repo.save_all(target if t.id == tx_id else t for t in repo.iter_all())


def delete_transaction(service: BudgetService, tx_id: str) -> None:
    repo = service.transactions
    if not any(t.id == tx_id for t in repo.iter_all()):
        raise ValueError(f"없는 데이터입니다: {tx_id}")
    repo.save_all(t for t in repo.iter_all() if t.id != tx_id)



from datetime import datetime


def validate_month(value: str) -> str:
    try:
        parsed = datetime.strptime(value, "%Y-%m")
    except ValueError:
        raise ValueError("월 형식은 YYYY-MM입니다. 예: 2024-01")
    if parsed.strftime("%Y-%m") != value:
        raise ValueError("월 형식은 YYYY-MM입니다. 예: 2024-01")
    return value


def summarize(items: Iterable[Transaction], month: str) -> tuple[int, int, int, dict[str, int]]:
    count, income, expense = 0, 0, 0
    by_category: dict[str, int] = {}
    for tx in items:
        if not tx.date.startswith(month + "-"):
            continue
        count += 1
        if tx.type == "income":
            income += tx.amount
        else:
            expense += tx.amount
            by_category[tx.category] = by_category.get(tx.category, 0) + tx.amount
    return count, income, expense, by_category   



import csv

CSV_FIELDS = ["date", "type", "category", "amount", "memo", "tags"]


def export_csv(service: BudgetService, out: str, start: str | None,
               end: str | None, month: str | None) -> int:
    if not month and not (start and end):
        raise ValueError("--month 또는 --from과 --to를 입력하세요.")
    if month:
        validate_month(month)
    for day in (start, end):
        if day:
            validate_date(day)

    count = 0
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for tx in filter_transactions(service.transactions.iter_all(), start, end):
            if month and not tx.date.startswith(month + "-"):
                continue
            row = {key: getattr(tx, key) for key in CSV_FIELDS}
            row["tags"] = ",".join(tx.tags)
            writer.writerow(row)
            count += 1
    return count


def import_csv(service: BudgetService, source: str) -> tuple[int, int]:
    imported, skipped = 0, 0
    try:
        f = open(source, encoding="utf-8-sig", newline="")
    except FileNotFoundError:
        raise ValueError(f"가져올 파일이 없습니다: {source}")
    with f:
        reader = csv.DictReader(f)
        if not set(CSV_FIELDS[:4]).issubset(reader.fieldnames or []):
            raise ValueError("CSV 헤더에 date,type,category,amount가 필요합니다.")
        for row in reader:
            v = {key: (row.get(key) or "").strip() for key in CSV_FIELDS}
            try:
                service.add_transaction(v["date"], v["type"], v["category"],
                                        v["amount"], v["memo"], v["tags"])
                imported += 1
            except ValueError as e:
                print(f"[건너뜀] {reader.line_num}번째 줄: {e}")
                skipped += 1
    return imported, skipped 