from pytest import CaptureFixture

from aquiflux import main


def test_main(capsys: CaptureFixture[str]) -> None:
    """
    Test the main function
    :param capsys:
    :return:
    """
    main()
    captured = capsys.readouterr()
    assert captured.out == "Hello from aquiflux!\n"
