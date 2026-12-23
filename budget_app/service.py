from .models import Transaction, validate_amount, validate_date, validate_type
from .storage import BudgetStore, CategoryStore, TransactionRepository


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