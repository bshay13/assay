import json

import pytest

from appconf import load


def write(tmp_path, obj, name="cfg.json"):
    p = tmp_path / name
    p.write_text(json.dumps(obj))
    return str(p)


def test_load_returns_dict(tmp_path):
    path = write(tmp_path, {"name": "svc", "db": {"port": 5432}})
    assert load(path) == {"name": "svc", "db": {"port": 5432}}


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load(str(tmp_path / "nope.json"))


def test_bad_json(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    with pytest.raises(ValueError):
        load(str(p))
