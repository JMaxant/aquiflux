import re
from dataclasses import dataclass

_BSS_ID_PATTERN = re.compile(r"BSS[0-9]{3}[A-Z]{4}")


class InvalidBssId(ValueError):
    """Raised when the BSS ID is invalid"""


@dataclass(frozen=True)
class BssId:
    value: str

    @classmethod
    def parse(cls, raw: str) -> BssId:
        return cls(raw.strip().upper())

    def __post_init__(self) -> None:
        if _BSS_ID_PATTERN.fullmatch(self.value) is None:
            raise InvalidBssId(f"Invalid BSS ID: {self.value!r}")

    def __str__(self) -> str:
        return self.value
