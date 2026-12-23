import json
import sys
import time
from collections.abc import Callable
from functools import wraps


def handle_errors(func: Callable[..., int]) -> Callable[..., int]:
    @wraps(func)
    def wrapper(*args, **kwargs) -> int:
        try:
            return func(*args, **kwargs)
        except json.JSONDecodeError:
            print("[오류] 저장 파일 내용이 깨졌습니다.")
            print("[힌트] data 폴더의 파일을 확인하세요.")
        except ValueError as e:
            print(f"[오류] {e}")
            print("[힌트] 입력값을 확인하세요.")
        except OSError:
            print("[오류] 파일이나 폴더를 사용할 수 없습니다.")
            print("[힌트] --data-dir 경로와 파일 권한을 확인하세요.")
        except (KeyboardInterrupt, EOFError):
            print("\n[취소] 입력이 중단되었습니다.")
        except Exception as e:
            print(f"[오류] 예상하지 못한 문제: {type(e).__name__}")
            print("[힌트] 입력값과 저장 파일을 확인하세요.")
        return 1

    return wrapper


def measure_time(func: Callable[..., int]) -> Callable[..., int]:
    @wraps(func)
    def wrapper(*args, **kwargs) -> int:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"[로그] {func.__name__} {elapsed:.3f}초", file=sys.stderr)

    return wrapper



import argparse

from .models import validate_amount, validate_date, validate_type
from .service import validate_month


def validate_options(
    func: Callable[[argparse.Namespace], int],
) -> Callable[[argparse.Namespace], int]:
    checks = {
        "month": validate_month, "start": validate_date,
        "end": validate_date, "type": validate_type,
        "amount": validate_amount,
    }

    @wraps(func)
    def wrapper(args: argparse.Namespace) -> int:
        for name, check in checks.items():
            value = getattr(args, name, None)
            if value is not None:
                check(value)
        for name in ("limit", "top"):
            value = getattr(args, name, None)
            if value is not None and value <= 0:
                raise ValueError(f"--{name}은 1 이상이어야 합니다.")
        start = getattr(args, "start", None)
        end = getattr(args, "end", None)
        if start and end and start > end:
            raise ValueError("시작일이 끝일보다 늦습니다.")
        return func(args)

    return wrapper



import os
from pathlib import Path


def with_lock(
    func: Callable[[argparse.Namespace], int],
) -> Callable[[argparse.Namespace], int]:
    @wraps(func)
    def wrapper(args: argparse.Namespace) -> int:
        read_only = (args.command in ("list", "search", "summary", "export")
                     or getattr(args, "action", None) == "list")
        if read_only:
            return func(args)
        folder = Path(args.data_dir)
        folder.mkdir(parents=True, exist_ok=True)
        lock = folder / ".lock"
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise ValueError(
                f"다른 창에서 저장 작업 중입니다. 작업 중인 창이 없다면 {lock} 파일을 삭제하세요.")
        try:
            return func(args)
        finally:
            os.close(fd)
            os.remove(lock)

    return wrapper