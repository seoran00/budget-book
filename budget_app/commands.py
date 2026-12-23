import argparse
from collections.abc import Callable

from .models import validate_amount, validate_date, validate_type
from .service import BudgetService


def ask(prompt: str, check: Callable[[str], object]) -> str:
    while True:
        value = input(prompt).strip()
        try:
            check(value)
            return value
        except ValueError as e:
            print(f"[오류] {e}")


def cmd_category(args: argparse.Namespace, service: BudgetService) -> int:
    if args.action == "list":
        for name in service.list_categories():
            print(f"- {name}")
        return 0

    name = input("카테고리명: ").strip()
    if args.action == "add":
        service.add_category(name)
        print(f"[저장 완료] category={name}")
    else:
        service.remove_category(name)
        print(f"[삭제 완료] category={name}")
    return 0


def cmd_add(args: argparse.Namespace, service: BudgetService) -> int:
    date = ask("날짜(YYYY-MM-DD): ", validate_date)
    type_ = ask("타입(income/expense): ", validate_type)
    category = ask("카테고리: ", service.check_category)
    amount = ask("금액(양수): ", validate_amount)
    memo = input("메모(선택): ").strip()
    tags = input("태그(쉼표로 구분): ").strip()
    tx = service.add_transaction(date, type_, category, amount, memo, tags)
    print(f"[저장 완료] id={tx.id}")
    return 0



def format_tx(tx) -> str:
    tags = ",".join(tx.tags)
    return (f"{tx.id} | {tx.date} | {tx.type:<7} | {tx.category} | "
            f"{tx.amount} | {tx.memo} | {tags}")


def cmd_list(args: argparse.Namespace, service: BudgetService) -> int:
    import heapq

    if args.limit <= 0:
        raise ValueError("--limit은 1 이상이어야 합니다.")
    latest = heapq.nlargest(
        args.limit,
        service.transactions.iter_all(),
        key=lambda t: (t.date, t.id),
    )
    if not latest:
        print("데이터 없음")
    for tx in latest:
        print(format_tx(tx))
    return 0



def cmd_search(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import filter_transactions

    matched = filter_transactions(
        service.transactions.iter_all(), args.start, args.end,
        args.category, args.type, args.q, args.tag,
    )
    result = sorted(matched, key=lambda t: (t.date, t.id), reverse=True)
    if not result:
        print("데이터 없음")
    for tx in result:
        print(format_tx(tx))
    return 0