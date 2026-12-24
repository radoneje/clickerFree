"""Сообщения воркера сразу на двух языках; выбор — настройка, не одновременный показ."""

import locale

MESSAGES = {
    "ru": {
        "copy_code": "Скопировать код",
        "copied": "Код скопирован",
        "copy_failed": "Не удалось скопировать. Повторить",
        "settings": "Открыть «Универсальный доступ»",
        "enable_access": "Чтобы листать слайды, включите ClickerFree. Путь: «Системные настройки → Конфиденциальность и безопасность → Универсальный доступ». Если приложения нет в списке, добавьте его кнопкой «+».",
        "edit": "Правка",
        "copy": "Скопировать",
        "select_all": "Выбрать всё",
        "quit": "Завершить ClickerFree",
        "connection_failed": "Нет связи с сервером. Проверьте подключение и запустите программу снова.",
        "accessibility": "Чтобы переключать слайды, разрешите воркеру управление в настройках macOS → Конфиденциальность и безопасность → Универсальный доступ.",
        "already_running": "Воркер уже запущен. Второй экземпляр завершён.",
        "starting": "Запуск воркера ClickerFree {version}…",
        "same_code": "Мой код [{code}], он не изменился.",
        "linked_code": "Мой код [{code}]. Компьютер уже привязан.",
        "new_code": "Новый код привязки: {code}. Введите его в личном кабинете.",
        "check_failed": "Не удалось проверить привязку. Проверьте соединение и перезапустите ClickerFree.",
        "pairing_code": "Код привязки: {code}",
        "pairing_confirmed": "Компьютер привязан.",
        "pairing_expired": "Код привязки истёк. Запустите воркер заново.",
        "connected": "Подключено к серверу.",
        "disconnected": "Связь с сервером потеряна. Переподключение…",
        "version_unsupported": "Версия {version} не поддерживается. Минимальная: {min}. Обновите воркер.",
        "version_check_failed": "Не удалось проверить версию. Повторная попытка…",
        "keyring_unavailable": "Системное хранилище секретов недоступно: {error}",
        "unsupported_os": "Этот воркер поддерживает только macOS. Для Windows используйте нативный воркер.",
        "update_available": "Доступно обновление {version}. Скачайте вручную: {url}",
        "goodbye": "Воркер остановлен.",
    },
    "en": {
        "copy_code": "Copy code",
        "copied": "Code copied",
        "copy_failed": "Copy failed. Try again",
        "settings": "Open Accessibility Settings",
        "enable_access": "To switch slides, enable ClickerFree in System Settings → Privacy & Security → Accessibility. If the app is missing, use the + button to add it.",
        "edit": "Edit",
        "copy": "Copy",
        "select_all": "Select All",
        "quit": "Quit ClickerFree",
        "connection_failed": "Cannot reach the server. Check your connection and restart the app.",
        "accessibility": "To switch slides, allow the worker in macOS Settings → Privacy & Security → Accessibility.",
        "already_running": "The worker is already running. The second instance exited.",
        "starting": "Starting ClickerFree worker {version}…",
        "same_code": "My code [{code}] has not changed.",
        "linked_code": "My code [{code}]. This computer is already linked.",
        "new_code": "New pairing code: {code}. Enter it in the dashboard.",
        "check_failed": "Unable to check pairing. Check the connection and restart ClickerFree.",
        "pairing_code": "Pairing code: {code}",
        "pairing_confirmed": "Computer linked.",
        "pairing_expired": "The pairing code expired. Restart the worker.",
        "connected": "Connected to the server.",
        "disconnected": "Lost connection to the server. Reconnecting…",
        "version_unsupported": "Version {version} is unsupported. Minimum: {min}. Update the worker.",
        "version_check_failed": "Version check failed. Retrying…",
        "keyring_unavailable": "System secret storage is unavailable: {error}",
        "unsupported_os": "This worker supports macOS only. Use the native Windows worker on Windows.",
        "update_available": "Update {version} is available. Download manually: {url}",
        "goodbye": "Worker stopped.",
    },
}


def detect_lang(explicit: str | None = None, configured: str | None = None) -> str:
    for candidate in (explicit, configured):
        if candidate in MESSAGES:
            return candidate
    try:
        os_lang = (locale.getlocale()[0] or "").lower()
    except (ValueError, TypeError):
        os_lang = ""
    if os_lang.startswith("ru"):
        return "ru"
    if os_lang.startswith("en"):
        return "en"
    return "ru"


def t(lang: str, key: str, **params: object) -> str:
    return MESSAGES[lang][key].format(**params)
