import pytest

from aquiflux.domain.bss_id import BssId, InvalidBssId


def test_bss_id_valid_parsing() -> None:
    assert BssId.parse("BSS001TTQQ").value == "BSS001TTQQ"


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param("bss001ttqq", id="lowercased-valid-input"),
        pytest.param(" bss001ttqq ", id="lowercased-whitespaces-valid-input"),
    ],
)
def test_bss_id_invalid_construct(raw: str) -> None:
    with pytest.raises(InvalidBssId):
        BssId(raw)


def test_bss_ids_with_same_value_are_equal() -> None:
    assert BssId("BSS001TTQQ") == BssId("BSS001TTQQ")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("bss001ttqq", "BSS001TTQQ", id="lowercase-case-value-sanitized"),
        pytest.param(" BSS001TTQQ", "BSS001TTQQ", id="leading-whitespace-sanitized"),
        pytest.param(
            " bss001ttqq ", "BSS001TTQQ", id="whitespaces-lowercase-sanitized"
        ),
    ],
)
def test_bss_id_input_is_sanitized(raw: str, expected: str) -> None:
    assert BssId.parse(raw).value == expected


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param("07004X0046/D6-20", id="provides-bss-code"),
        pytest.param("BSS001TTQ", id="bss-id-missing-one-char"),
        pytest.param("BSS004JCEA/X", id="bss-id-with-suffix"),
        pytest.param(" ", id="whitespace-only"),
        pytest.param("", id="empty-string"),
        pytest.param("BSS001TTQQQQQ", id="too-long-bss-id"),
        pytest.param("BSSTTQQ001", id="right-parts-wrong-order"),
    ],
)
def test_bss_id_invalid_parsing(raw: str) -> None:
    with pytest.raises(InvalidBssId):
        BssId.parse(raw)
