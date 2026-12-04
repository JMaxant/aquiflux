from pytest import CaptureFixture

from aquiflux import main


def test_main_print_greetings(capsys: CaptureFixture[str]) -> None:
    main()
    captured = capsys.readouterr()
    assert captured.out == "Hello from aquiflux!\n"
