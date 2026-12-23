import argparse

from .decorators import handle_errors, measure_time
from .storage import BudgetStore, CategoryStore, TransactionRepository

COMMANDS = {
    "add": "거래 추가",
    "list": "거래 목록",
    "search": "거래 검색",
    "summary": "월별 요약",
    "budget": "예산 설정",
    "category": "카테고리 관리",
    "update": "거래 수정",
    "delete": "거래 삭제",
    "import": "CSV 가져오기",
    "export": "CSV 내보내기",
}


def add_help(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-h", "-help", "--help", action="help", help="사용법 보기")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="budget_app", add_help=False)
    add_help(parser)
    subs = parser.add_subparsers(dest="command", required=True)

    for name, text in COMMANDS.items():
        sub = subs.add_parser(name, help=text, description=text, add_help=False)
        add_help(sub)
        sub.add_argument("-data-dir", "--data-dir", default="data", help="저장 폴더")
        if name == "category":
            sub.add_argument("action", choices=["add", "list", "remove"])
        if name == "budget":
            sub.add_argument("action", choices=["set"])

    return parser


@handle_errors
@measure_time
def run(args: argparse.Namespace) -> int:
    TransactionRepository(args.data_dir)
    CategoryStore(args.data_dir)
    BudgetStore(args.data_dir)
    print(f"[준비 중] {args.command} 기능")
    return 0


def main() -> int:
    return run(build_parser().parse_args())