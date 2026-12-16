import pytest


@pytest.fixture(autouse=True)
def no_user_config(tmp_path_factory, monkeypatch):
    """Never let a real config file on the developer's machine change test results."""
    home = tmp_path_factory.mktemp("config-home")
    monkeypatch.delenv("TIDY_CONFIG", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    monkeypatch.setenv("APPDATA", str(home))
    monkeypatch.delenv("NO_COLOR", raising=False)
