import pytest

from aquiflux.domain.department_code import DepartmentCode, InvalidDepartmentCode


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("01", "01", id="range-01-19-first"),
        pytest.param("19", "19", id="range-01-19-last"),
        pytest.param("21", "21", id="range-21-95-first"),
        pytest.param("95", "95", id="range-21-95-last"),
        pytest.param("75", "75", id="valid-department"),
        pytest.param("2A", "2A", id="Corse-du-Sud"),
        pytest.param("2B", "2B", id="Haute-Corse"),
        pytest.param("971", "971", id="Guadeloupe"),
        pytest.param("974", "974", id="Reunion"),
        pytest.param("976", "976", id="Mayotte"),
        pytest.param("1", "01", id="parsing-padded"),
        pytest.param(" 1 ", "01", id="parsing-padded-trimmed"),
        pytest.param(" 11", "11", id="parsing-trimmed"),
        pytest.param("2a", "2A", id="parsing-uppercase"),
    ],
)
def test_department_code_valid_parsing(raw: str, expected: str) -> None:
    assert str(DepartmentCode.parse(raw)) == expected


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param("20", id="invalid-department-20"),
        pytest.param("", id="empty-string"),
        pytest.param("00", id="outer-lower-bound"),
        pytest.param("2C", id="invalid-department-2C"),
        pytest.param("whatever", id="invalid-string"),
        pytest.param("96", id="outer-upper-bound"),
        pytest.param("975", id="non-existent-overseas-department-975"),
        pytest.param("977", id="non-existent-overseas-department-977"),
    ],
)
def test_department_code_invalid_parsing(raw: str) -> None:
    with pytest.raises(InvalidDepartmentCode):
        DepartmentCode.parse(raw)


@pytest.mark.parametrize(
    "code",
    [
        pytest.param(" 35 ", id="untrimmed-input"),
        pytest.param("2a", id="lowercased-input"),
        pytest.param("1", id="unpadded-input"),
    ],
)
def test_department_code_constructor_rejects_invalid_input(code: str) -> None:
    with pytest.raises(InvalidDepartmentCode):
        DepartmentCode(code)


def test_department_code_is_equal_after_parsing() -> None:
    assert DepartmentCode.parse(" 2a ") == DepartmentCode.parse("2A")


def test_equal_department_codes_share_one_dict_key() -> None:
    """Codes are hashable by value: " 2a " retrieves what was stored under "2A"."""
    # Two different instances can hit the same entry if the have equal hashes and
    # compare equal. @dataclass(frozen=True) generates both __eq__ and __hash__ from
    # `value`; parse() normalizes " 2a " to "2A" first, so both instances hold the same value.
    # Therefore: we can lookup the value for "2A" using " 2a ".
    departments = {DepartmentCode.parse("2A"): "Corse-du-Sud"}
    assert departments[DepartmentCode.parse(" 2a ")] == "Corse-du-Sud"
