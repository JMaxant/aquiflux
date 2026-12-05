import re
from dataclasses import dataclass

_DEPARTMENT_CODE_PATTERN = re.compile(
    r"0[1-9]|1[0-9]|2[AB]|2[1-9]|[3-8][0-9]|9[0-5]|97[1-4]|976"
)


class InvalidDepartmentCode(ValueError):
    """Raised when the department code is invalid."""


@dataclass(frozen=True)
class DepartmentCode:
    """Canonical form only; use parse for user input."""

    value: str

    @classmethod
    def parse(cls, raw: str) -> DepartmentCode:
        """Build from user input: trims, uppercases, zero-pads single digits."""
        code = raw.strip().upper()
        if len(code) == 1:
            code = code.zfill(2)
        return cls(code)

    def __post_init__(self) -> None:
        """Validates the department code."""
        if _DEPARTMENT_CODE_PATTERN.fullmatch(self.value) is None:
            raise InvalidDepartmentCode(f"Invalid department code {self.value!r}")

    def __str__(self) -> str:
        return self.value
