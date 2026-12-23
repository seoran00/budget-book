import calendar

from .models import validate_amount, validate_type
from .service import BudgetService, validate_month
from .storage import JsonlFile


def rule_file(data_dir: str) -> JsonlFile:
    return JsonlFile(data_dir, "recurring.jsonl")


def validate_day(value: str) -> int:
    if not value.isdecimal() or not 1 <= int(value) <= 31:
        raise ValueError("날짜는 1~31 사이의 숫자로 입력하세요.")
    return int(value)


def add_rule(service: BudgetService, data_dir: str, day: str, type_: str,
             category: str, amount: str, memo: str) -> str:
    file = rule_file(data_dir)
    rule_id = f"R{sum(1 for _ in file.read()) + 1:03d}"
    file.append({
        "id": rule_id,
        "day": validate_day(day),
        "type": validate_type(type_),
        "category": service.check_category(category),
        "amount": validate_amount(amount),
        "memo": memo,
    })
    return rule_id


def run_rules(service: BudgetService, data_dir: str, month: str) -> tuple[int, int]:
    validate_month(month)
    year, mon = map(int, month.split("-"))
    last_day = calendar.monthrange(year, mon)[1]
    created, skipped = 0, 0

    for rule in rule_file(data_dir).read():
        tag = f"recur-{rule['id']}"
        if any(t.date.startswith(month) and tag in t.tags
               for t in service.transactions.iter_all()):
            skipped += 1
            continue
        date = f"{month}-{min(rule['day'], last_day):02d}"
        service.add_transaction(date, rule["type"], rule["category"],
                                str(rule["amount"]), rule["memo"], tag)
        created += 1
    return created, skipped