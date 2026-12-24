"""Точка входа воркера: mutex, конфигурация, привязка, проверка версии, соединение."""

import argparse
import json
import sys
import time
import urllib.request
import uuid

from . import __version__
from .client import build_client
from .config import config_dir, load_config, save_config
from .i18n import detect_lang, t
from .pairing import current_arch, current_os, is_linked, fetch_result, request_code
from .release import suggest_update
from .secrets import saved_code, save_code, get_device_credentials, get_worker_secret, store_device_credentials
from .single_instance import InstanceLock
from .version import fetch_version, is_supported


def report_first_run(cfg) -> None:
    if not cfg.first_run_event_id:
        cfg.first_run_event_id = str(uuid.uuid4())
        save_config(cfg)
    payload = json.dumps(
        {
            "installId": cfg.install_id,
            "eventId": cfg.first_run_event_id,
            "os": current_os(),
            "arch": current_arch(),
            "appVersion": __version__,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{cfg.server}/api/worker/first-run",
        data=payload,
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5):
            pass
    except Exception:  # noqa: BLE001 - аналитика не должна мешать запуску
        pass


def resume_or_pair(cfg, secret, lang, on_code=None):
    device_id, credential = get_device_credentials()
    code = saved_code()
    if device_id and credential and is_linked(cfg.server, cfg.install_id, device_id, credential):
        # Older releases did not store the original pairing code.
        return device_id, credential, t(lang, "same_code", code=code) if code else t(lang, "pairing_confirmed")

    result = fetch_result(cfg.server, cfg.install_id, secret, code) if code else None
    if not result or result["status"] == "expired":
        key = "new_code" if code or device_id else "pairing_code"
        code = request_code(cfg.server, cfg, secret)["code"]
        save_code(code)
        result = None
    else:
        key = "same_code"
    if not result or result["status"] == "pending":
        message = t(lang, key, code=code)
        if on_code:
            on_code(message, code)
        else:
            print(message, flush=True)
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        result = result or fetch_result(cfg.server, cfg.install_id, secret, code)
        if result["status"] == "confirmed":
            store_device_credentials(result["deviceId"], result["credential"])
            return result["deviceId"], result["credential"], t(lang, "linked_code", code=code)
        if result["status"] == "expired":
            break
        result = None
        time.sleep(2)
    print(t(lang, "pairing_expired"))
    return None


def main(argv: list[str] | None = None, *, on_code=None) -> int:
    parser = argparse.ArgumentParser(prog="clickerfree-worker")
    parser.add_argument("--server", help="адрес сервиса / service URL")
    parser.add_argument("--api-url", help="прямой адрес API для Socket.IO / direct API URL for Socket.IO")
    parser.add_argument("--lang", choices=["ru", "en"], help="язык сообщений / message language")
    parser.add_argument("--name", help="название компьютера / computer name")
    args = parser.parse_args(argv)

    cfg = load_config()
    if args.server:
        cfg.server = args.server.rstrip("/")
    if args.api_url:
        cfg.api_server = args.api_url.rstrip("/")
    if args.name:
        cfg.name = args.name[:64]
    if args.lang:
        cfg.lang = args.lang
    save_config(cfg)
    lang = detect_lang(args.lang, cfg.lang)

    lock = InstanceLock(config_dir() / "worker.lock")
    if not lock.acquire():
        print(t(lang, "already_running"))
        return 0

    try:
        print(t(lang, "starting", version=__version__))
        try:
            secret = get_worker_secret()
        except Exception as err:  # noqa: BLE001 - системное хранилище может быть недоступно
            print(t(lang, "keyring_unavailable", error=err))
            return 1

        from .pairing import current_arch, current_os

        info = None
        for attempt in range(3):
            try:
                info = fetch_version(cfg.server, current_os(), current_arch())
                break
            except Exception:  # noqa: BLE001 - сеть может быть недоступна
                print(t(lang, "version_check_failed"))
                time.sleep(2**attempt)
        if info is not None and not is_supported(info):
            print(
                t(
                    lang,
                    "version_unsupported",
                    version=__version__,
                    min=info.get("minSupportedVersion", "?"),
                )
            )
            return 1
        if info is not None:
            suggest_update(info, lang)
        report_first_run(cfg)

        try:
            linked = resume_or_pair(cfg, secret, lang, on_code)
        except (OSError, ValueError, KeyError):
            print(t(lang, "check_failed"))
            return 1
        if not linked:
            return 1
        device_id, credential, label = linked
        print(label, flush=True)
        sio, auth = build_client(device_id, credential, lang, label=label)
        sio.connect(
            cfg.api_server or cfg.server,
            namespaces=["/worker"],
            auth=auth,
            transports=["websocket"],
        )
        sio.wait()
        return 0
    except KeyboardInterrupt:
        print(t(lang, "goodbye"))
        return 0
    finally:
        lock.release()


if __name__ == "__main__":
    sys.exit(main())
