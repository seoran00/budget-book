from dataclasses import asdict, dataclass, field
from datetime import datetime


@dataclass
class Transaction:
    id: str
    type: str
    date: str
    amount: int
    category: str
    memo: str = ""
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        return cls(**data)


def validate_date(value: str) -> str:
    message = "날짜 형식이 올바르지 않습니다. 예: 2024-01-15"
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(message)
    if parsed.strftime("%Y-%m-%d") != value:
        raise ValueError(message)
    return value


def validate_type(value: str) -> str:
    if value not in ("income", "expense"):
        raise ValueError("타입은 income 또는 expense만 가능합니다.")
    return value


def validate_amount(value: str) -> int:
    if not value.isdecimal() or int(value) <= 0:
        raise ValueError("금액은 1 이상의 정수로 입력하세요.")
    return int(value)