import argparse
import sys
from typing import NoReturn

from . import commands
from .decorators import handle_errors, measure_time, validate_options, with_lock
from .service import BudgetService

HELP = {
    "add": "거래 추가", "list": "거래 목록", "search": "거래 검색",
    "summary": "월별 요약", "budget": "예산 설정", "category": "카테고리 관리",
    "update": "거래 수정", "delete": "거래 삭제",
    "import": "CSV 가져오기", "export": "CSV 내보내기",
    "backup": "데이터 백업", "recur": "반복 내역",
}


class KoreanParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(f"[오류] 명령어나 옵션이 올바르지 않습니다. ({message})")
        print("[힌트] python -m budget_app -help 로 사용법을 확인하세요.")
        sys.exit(2)


def add_help(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-h", "-help", "--help", action="help", help="사용법 보기")


def option(parser: argparse.ArgumentParser, name: str, **kwargs) -> None:
    parser.add_argument(f"-{name}", f"--{name}", **kwargs)


def build_parser() -> argparse.ArgumentParser:
    parser = KoreanParser(prog="budget_app", add_help=False)
    add_help(parser)
    subs = parser.add_subparsers(dest="command", required=True)
    p = {}
    for name, text in HELP.items():
        p[name] = subs.add_parser(name, help=text, description=text, add_help=False)
        add_help(p[name])
        option(p[name], "data-dir", default="data", help="저장 폴더")

    p["category"].add_argument("action", choices=["add", "list", "remove"])
    p["budget"].add_argument("action", choices=["set"])
    p["recur"].add_argument("action", choices=["add", "list", "run"])
    option(p["recur"], "month")
    option(p["budget"], "month", required=True)
    option(p["budget"], "amount", required=True)
    option(p["list"], "limit", type=int, default=10)
    for name in ("search", "export"):
        option(p[name], "from", dest="start")
        option(p[name], "to", dest="end")
    for name in ("category", "type", "q", "tag"):
        option(p["search"], name)
    option(p["summary"], "month", required=True)
    option(p["summary"], "top", type=int, default=3)
    for name in ("update", "delete"):
        option(p[name], "id", required=True)
    for name in ("date", "type", "category", "amount", "memo", "tags"):
        option(p["update"], name)
    option(p["import"], "from", dest="source", required=True)
    option(p["export"], "out", required=True)
    option(p["export"], "month")
    return parser


@handle_errors
@measure_time
@validate_options
@with_lock
def run(args: argparse.Namespace) -> int:
    handler = getattr(commands, f"cmd_{args.command}")
    return handler(args, BudgetService(args.data_dir))


def main() -> int:
    return run(build_parser().parse_args())