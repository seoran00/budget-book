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

## 클래스 책임과 분리 이유
| 클래스 | 책임 |
|---|---|
| Transaction | 거래 1건의 데이터 |
| JsonlFile | JSONL 읽기, 추가, 재작성 |
| TransactionRepository | 거래 저장과 조회, id 생성 |
| CategoryStore | 카테고리 저장 |
| BudgetStore | 월 예산 저장 |
| BudgetService | 카테고리 규칙, 거래 등록 |

파일 처리(저장 계층)와 업무 규칙(서비스 계층)을 나눠, 저장 형식이 바뀌어도 규칙의 수정을 줄입니다.

## 데코레이터
| 이름 | 역할 |
|---|---|
| handle_errors | 원인과 힌트 출력, 오류 코드 반환 |
| measure_time | 실행 시간 로그 |
| validate_options | 명령 옵션 검증 |
| with_lock | 저장 명령의 동시 실행 방지 |

## 타입 힌트의 이점
`def validate_amount(value: str) -> int:`는 문자열을 받아 정수를 돌려준다는 약속을 보여줍니다.
편집기와 정적 검사 도구가 잘못된 타입 사용을 찾는 데 도움이 됩니다.
실행 중에 자동 검사하지는 않으므로 입력 검증은 따로 합니다.

## JSONL을 선택한 이유
| 비교 | JSONL | CSV |
|---|---|---|
| 목록(tags) | 배열 그대로 저장 | 문자열로 변환 필요 |
| 숫자 타입 | 유지 | 읽을 때 변환 필요 |
| 용량 | 키 이름이 반복돼 큼 | 작음 |
| 표 프로그램 | 열기 불편 | 편리 |

저장은 태그와 타입 유지에 유리한 JSONL, 교환(import/export)은 CSV를 사용합니다.

## 10만 건일 때의 병목과 개선안
| 명령 | 병목 | 개선안 |
|---|---|---|
| add | id를 만들려고 전체를 읽음 | 마지막 id를 별도 파일에 저장 |
| import | 행마다 전체를 읽음. 10만 건에 1만 행을 넣으면 10억 줄 이상 읽음 | 마지막 id를 한 번만 구해 증가 |
| update/delete | 전체를 여러 번 읽고 재작성 | 월별 파일 분리 |
| search | 결과가 많으면 메모리에 모아 정렬 | 월별 파일, 결과 개수 제한 |

list는 최신 N건만 메모리에 유지합니다.

## 저장 안전장치
- 재작성은 임시 파일에 쓴 뒤 `os.replace`로 교체합니다.
- 재작성 직전 내용은 `.bak` 파일로 남깁니다. 복구할 때는 `.bak`을 원래 이름으로 복사합니다.
- 저장 명령은 `.lock` 파일로 동시 실행을 막습니다. 비정상 종료로 남으면 실행 중인 작업이 없는지 확인하고 삭제합니다.
## 실행 화면

### 01_setup

![01_setup](screenshots/01_setup.png)

### 02_help

![02_help](screenshots/02_help.png)

### 03_model

![03_model](screenshots/03_model.png)

### 04_storage

![04_storage](screenshots/04_storage.png)

### 05_decorator

![05_decorator](screenshots/05_decorator.png)

### 06_category

![06_category](screenshots/06_category.png)

### 07_add

![07_add](screenshots/07_add.png)

### 08_list

![08_list](screenshots/08_list.png)

### 09_search

![09_search](screenshots/09_search.png)

### 10_update_delete

![10_update_delete](screenshots/10_update_delete.png)

### 11_summary

![11_summary](screenshots/11_summary.png)

### 12_import_export

![12_import_export](screenshots/12_import_export.png)

### 13_backup

![13_backup](screenshots/13_backup.png)

### 14_table

![14_table](screenshots/14_table.png)

### 15_recur

![15_recur](screenshots/15_recur.png)

### 16_readme

![16_readme](screenshots/16_readme.png)

### 16_readme_1

![16_readme_1](screenshots/16_readme_1.png)

### 16_readme_2

![16_readme_2](screenshots/16_readme_2.png)

### 17_final_check_1

![17_final_check_1](screenshots/17_final_check_1.png)

### 17_final_check_2

![17_final_check_2](screenshots/17_final_check_2.png)

### 20_lock

![20_lock](screenshots/20_lock.png)

