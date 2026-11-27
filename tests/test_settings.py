from config.settings import Settings


def test_admin_ids_single_int_env(monkeypatch):
    monkeypatch.setenv("ADMIN_IDS", "5950362872")
    s = Settings(_env_file=None)
    assert s.admin_ids == [5950362872]


def test_admin_ids_comma_separated_env(monkeypatch):
    monkeypatch.setenv("ADMIN_IDS", "123456789, 987654321")
    s = Settings(_env_file=None)
    assert s.admin_ids == [123456789, 987654321]


def test_admin_ids_json_list_env(monkeypatch):
    monkeypatch.setenv("ADMIN_IDS", "[111, 222]")
    s = Settings(_env_file=None)
    assert s.admin_ids == [111, 222]


def test_admin_ids_empty_env(monkeypatch):
    monkeypatch.setenv("ADMIN_IDS", "")
    s = Settings(_env_file=None)
    assert s.admin_ids == []


def test_admin_ids_direct_int_kwarg():
    s = Settings(_env_file=None, admin_ids=5950362872)
    assert s.admin_ids == [5950362872]
