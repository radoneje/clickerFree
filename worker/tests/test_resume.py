from unittest.mock import Mock

from clickerfree_worker import __main__ as worker
from clickerfree_worker.config import Config
from clickerfree_worker.secrets import save_code, saved_code


def test_resume_restart_and_relink(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CLICKERFREE_SECRET_FILE", str(tmp_path / "state.json"))
    cfg = Config("install", "pc")
    save_code("ABCDEFGH")
    confirmed = {"status": "confirmed", "deviceId": "device", "credential": "first"}
    result = Mock(side_effect=[
        {"status": "pending"}, confirmed, {"status": "expired"},
        dict(confirmed, credential="second"),
    ])
    request = Mock(return_value={"code": "BBBBCCCC"})
    monkeypatch.setattr(worker, "request_code", request)
    monkeypatch.setattr(worker, "fetch_result", result)
    monkeypatch.setattr(worker, "is_linked", Mock(side_effect=[True, False]))
    monkeypatch.setattr(worker.time, "sleep", lambda _: None)
    assert worker.resume_or_pair(cfg, "secret", "ru")[:2] == ("device", "first")
    assert "Мой код [ABCDEFGH], он не изменился" in capsys.readouterr().out
    assert "ABCDEFGH" in worker.resume_or_pair(cfg, "secret", "ru")[2]
    request.assert_not_called()
    assert worker.resume_or_pair(cfg, "secret", "ru")[:2] == ("device", "second")
    assert saved_code() == "BBBBCCCC"
    request.assert_called_once()
