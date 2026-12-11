"""Smoke test to verify the test harness and package import work."""


def test_package_imports() -> None:
    """The baiiplus package must import cleanly."""
    import baiiplus  # noqa: F401

    assert baiiplus.__version__


def test_true() -> None:
    """Trivial sanity check."""
    assert True
