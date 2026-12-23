import argparse
from collections.abc import Callable

from .models import validate_amount, validate_date, validate_type
from .formatter import format_tx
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



def cmd_update(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import update_transaction

    keys = ("date", "type", "category", "amount", "memo", "tags")
    update_transaction(service, args.id, {k: getattr(args, k) for k in keys})
    print(f"[수정 완료] id={args.id}")
    return 0


def cmd_delete(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import delete_transaction

    delete_transaction(service, args.id)
    print(f"[삭제 완료] id={args.id}")
    return 0



def cmd_budget(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import validate_month

    month = validate_month(args.month)
    amount = validate_amount(args.amount)
    service.budgets.set(month, amount)
    print(f"[저장 완료] {month} 예산 {amount}원")
    return 0


def cmd_summary(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import summarize, validate_month

    month = validate_month(args.month)
    if args.top <= 0:
        raise ValueError("--top은 1 이상이어야 합니다.")
    count, income, expense, by_category = summarize(
        service.transactions.iter_all(), month)
    budget = service.budgets.get(month)

    if count == 0:
        print("데이터 없음")
    else:
        print(f"총 수입: {income}원")
        print(f"총 지출: {expense}원")
        print(f"잔액: {income - expense}원")
    if budget is not None:
        print(f"예산: {budget}원 (사용률 {expense / budget * 100:.1f}%)")
        if expense > budget:
            print(f"[경고] 예산을 {expense - budget}원 초과했습니다!")
    if by_category:
        print(f"\n지출 TOP {args.top}")
        ranked = sorted(by_category.items(), key=lambda x: x[1], reverse=True)
        for i, (name, total) in enumerate(ranked[:args.top], 1):
            print(f"{i}) {name} {total}원")
    return 0



def cmd_export(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import export_csv

    count = export_csv(service, args.out, args.start, args.end, args.month)
    print(f"[완료] {args.out} ({count} records)")
    return 0


def cmd_import(args: argparse.Namespace, service: BudgetService) -> int:
    from .service import import_csv

    imported, skipped = import_csv(service, args.source)
    print(f"[완료] imported={imported}, skipped={skipped}")
    return 0



def cmd_backup(args: argparse.Namespace, service: BudgetService) -> int:
    import shutil
    from datetime import datetime
    from pathlib import Path

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    target = Path(args.data_dir) / "backups" / stamp
    target.mkdir(parents=True)
    for path in Path(args.data_dir).glob("*.jsonl"):
        shutil.copy2(path, target / path.name)
    print(f"[백업 완료] {target}")
    return 0



def cmd_recur(args: argparse.Namespace, service: BudgetService) -> int:
    from .recurring import add_rule, rule_file, run_rules, validate_day

    if args.action == "list":
        for r in rule_file(args.data_dir).read():
            print(f"{r['id']} | 매달 {r['day']}일 | {r['type']} | "
                  f"{r['category']} | {r['amount']} | {r['memo']}")
    elif args.action == "add":
        day = ask("매달 며칠(1~31): ", validate_day)
        type_ = ask("타입(income/expense): ", validate_type)
        category = ask("카테고리: ", service.check_category)
        amount = ask("금액(양수): ", validate_amount)
        memo = input("메모(선택): ").strip()
        rule_id = add_rule(service, args.data_dir, day, type_,
                           category, amount, memo)
        print(f"[저장 완료] rule={rule_id}")
    else:
        if not args.month:
            raise ValueError("--month YYYY-MM을 입력하세요.")
        created, skipped = run_rules(service, args.data_dir, args.month)
        print(f"[완료] created={created}, skipped={skipped}")
    return 0