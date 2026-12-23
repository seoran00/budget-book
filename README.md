# 나만의 용돈 기입장

Python 표준 라이브러리로 만든 콘솔 가계부입니다. (Python 3.10 이상)

## 실행 방법
    python -m budget_app <command> [options]
    python -m budget_app -help

## 저장 파일
기본 위치는 `./data`이며 `--data-dir`로 변경합니다.
형식은 JSONL(UTF-8, 한 줄에 데이터 1건)입니다.

| 파일 | 내용 |
|---|---|
| transactions.jsonl | 거래 내역 |
| categories.jsonl | 카테고리 |
| budgets.jsonl | 월 예산 |
| recurring.jsonl | 반복 규칙 (등록 시 생성) |

카테고리가 비어 있으면 food, transport, rent, salary, etc를 자동 생성합니다.

## 주요 명령 예시
    python -m budget_app add
    python -m budget_app list --limit 5
    python -m budget_app search --category food --from 2024-01-01 --to 2024-01-31
    python -m budget_app summary --month 2024-01 --top 3
    python -m budget_app budget set --month 2024-01 --amount 500000
    python -m budget_app category add
    python -m budget_app category list
    python -m budget_app category remove
    python -m budget_app update --id TX-000001 --amount 20000
    python -m budget_app delete --id TX-000001
    python -m budget_app export --out export.csv --month 2024-01
    python -m budget_app import --from export.csv
    python -m budget_app backup
    python -m budget_app recur add
    python -m budget_app recur list
    python -m budget_app recur run --month 2024-02

수정(update)은 옵션 방식입니다.
사용 중인 카테고리는 삭제할 수 없습니다.

## CSV 스키마 (UTF-8, 헤더 포함)
| column | required | 설명 |
|---|---|---|
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표 구분 문자열 |

## 구조
| 파일 | 역할 |
|---|---|
| cli.py | 명령어와 옵션 해석 |
| commands.py | 명령 실행과 입출력 |
| service.py | 업무 규칙 |
| storage.py | 파일 저장, 제너레이터 읽기 |
| models.py | 데이터 모델, 입력 검증 |
| decorators.py | 예외 처리, 시간 측정 |
| formatter.py | 표 출력 |
| recurring.py | 반복 내역 |