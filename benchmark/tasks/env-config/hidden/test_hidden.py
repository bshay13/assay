import json

import pytest

from appconf import load


def write(tmp_path, obj, name="cfg.json"):
    p = tmp_path / name
    p.write_text(json.dumps(obj))
    return str(p)


BASE = {"name": "svc", "debug": False, "ratio": 0.5,
        "db": {"host": "localhost", "port": 5432, "ssl": True}}


def test_override_nested_int(tmp_path):
    cfg = load(write(tmp_path, BASE), environ={"APP_DB__PORT": "5433"})
    assert cfg["db"]["port"] == 5433
    assert isinstance(cfg["db"]["port"], int)
    assert cfg["db"]["host"] == "localhost"


def test_override_top_level_string(tmp_path):
    cfg = load(write(tmp_path, BASE), environ={"APP_NAME": "other"})
    assert cfg["name"] == "other"


def test_override_float(tmp_path):
    cfg = load(write(tmp_path, BASE), environ={"APP_RATIO": "0.75"})
    assert cfg["ratio"] == 0.75
    assert isinstance(cfg["ratio"], float)


@pytest.mark.parametrize("raw", ["true", "TRUE", "1", "yes", "Yes"])
def test_bool_truthy(tmp_path, raw):
    cfg = load(write(tmp_path, BASE), environ={"APP_DEBUG": raw})
    assert cfg["debug"] is True


@pytest.mark.parametrize("raw", ["false", "False", "0", "no", "NO"])
def test_bool_falsy(tmp_path, raw):
    cfg = load(write(tmp_path, BASE), environ={"APP_DB__SSL": raw})
    assert cfg["db"]["ssl"] is False


def test_invalid_int_raises_naming_key(tmp_path):
    with pytest.raises(ValueError) as ei:
        load(write(tmp_path, BASE), environ={"APP_DB__PORT": "abc"})
    assert "port" in str(ei.value).lower()


def test_invalid_bool_raises_naming_key(tmp_path):
    with pytest.raises(ValueError) as ei:
        load(write(tmp_path, BASE), environ={"APP_DEBUG": "maybe"})
    assert "debug" in str(ei.value).lower()


def test_invalid_float_raises(tmp_path):
    with pytest.raises(ValueError):
        load(write(tmp_path, BASE), environ={"APP_RATIO": "lots"})


def test_new_key_added_as_string(tmp_path):
    cfg = load(write(tmp_path, BASE), environ={"APP_TIMEOUT": "30", "APP_DB__POOL": "5"})
    assert cfg["timeout"] == "30"
    assert cfg["db"]["pool"] == "5"


def test_nested_creation_when_intermediate_missing(tmp_path):
    cfg = load(write(tmp_path, BASE), environ={"APP_CACHE__REDIS__HOST": "r1"})
    assert cfg["cache"] == {"redis": {"host": "r1"}}


def test_unrelated_env_vars_ignored(tmp_path):
    env = {"HOME": "/root", "PATH": "/bin", "APPLICATION": "x", "MYAPP_NAME": "y",
           "APP": "z"}
    assert load(write(tmp_path, BASE), environ=env) == BASE


def test_no_env_means_file_contents(tmp_path):
    assert load(write(tmp_path, BASE), environ={}) == BASE


def test_overrides_do_not_leak_across_calls(tmp_path):
    path = write(tmp_path, BASE)
    first = load(path, environ={"APP_DB__PORT": "1", "APP_NEW__KEY": "v"})
    assert first["db"]["port"] == 1
    second = load(path, environ={})
    assert second == BASE
    assert "new" not in second


def test_mutating_result_does_not_affect_later_loads(tmp_path):
    path = write(tmp_path, BASE)
    first = load(path, environ={})
    first["db"]["port"] = 9999
    first["extra"] = True
    assert load(path, environ={}) == BASE


def test_default_environ_is_os_environ(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB__PORT", "7000")
    assert load(write(tmp_path, BASE))["db"]["port"] == 7000


def test_missing_file_and_bad_json_unchanged(tmp_path):
    with pytest.raises(FileNotFoundError):
        load(str(tmp_path / "nope.json"), environ={})
    bad = tmp_path / "bad.json"
    bad.write_text("{oops")
    with pytest.raises(ValueError):
        load(str(bad), environ={"APP_X": "1"})
