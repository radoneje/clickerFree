"""Check Cocoa shortcut dispatch without modifying the user's clipboard."""

import sys
from pathlib import Path

import pytest

ui = pytest.importorskip("AppKit")


class CopyProbe(ui.NSTextView):
    def copy_(self, sender):
        self.copied = self.string().substringWithRange_(self.selectedRange())


@pytest.mark.parametrize("lang", ["ru", "en"])
def test_edit_shortcuts(lang, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from macos_app import build_menu

    ui.NSApplication.sharedApplication()
    menu = build_menu(lang)
    edit = menu.itemAtIndex_(1).submenu()
    view = CopyProbe.alloc().initWithFrame_(((0, 0), (400, 100)))
    view.setString_("12345678")
    view.setEditable_(False)
    view.setSelectable_(True)
    for item in edit.itemArray():
        assert item.target() is None
        item.setTarget_(view)

    def command(key):
        event = ui.NSEvent.keyEventWithType_location_modifierFlags_timestamp_windowNumber_context_characters_charactersIgnoringModifiers_isARepeat_keyCode_(
            ui.NSEventTypeKeyDown, (0, 0), ui.NSEventModifierFlagCommand,
            0, 0, None, key, key, False, {"c": 8, "a": 0}[key],
        )
        assert menu.performKeyEquivalent_(event)

    view.setSelectedRange_((1, 3))
    command("c")
    assert view.copied == "234"
    command("a")
    command("c")
    assert view.copied == "12345678"


@pytest.mark.parametrize("granted", [True, False])
def test_startup_accessibility_gate(monkeypatch, granted):
    from unittest.mock import Mock

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    import macos_app as app

    quartz = Mock()
    quartz.CGPreflightPostEventAccess.side_effect = [granted, False, True]
    quartz.CGRequestPostEventAccess.return_value = False
    monkeypatch.setattr(app, "Quartz", quartz)
    for key in ("threading", "show_status", "open_accessibility_settings", "AppHelper"):
        monkeypatch.setattr(app, key, Mock())

    app.start_when_authorized("ru")
    if granted:
        app.open_accessibility_settings.assert_not_called()
        quartz.CGRequestPostEventAccess.assert_not_called()
        app.AppHelper.callLater.assert_not_called()
    else:
        for _ in range(2):
            app.threading.Thread.assert_not_called()
            delay, callback, *args = app.AppHelper.callLater.call_args.args
            assert delay == 1
            callback(*args)
        app.show_status.assert_called_once()
        app.open_accessibility_settings.assert_called_once()
        quartz.CGRequestPostEventAccess.assert_called_once()
    app.threading.Thread.return_value.start.assert_called_once()


def test_copy_button_only_copies_active_code(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    import macos_app as app

    ui.NSApplication.sharedApplication()
    delegate = app.Delegate.alloc().init()
    button = ui.NSButton.buttonWithTitle_target_action_("", delegate, "copyCode:")
    board = ui.NSPasteboard.pasteboardWithUniqueName()
    monkeypatch.setattr(app, "lang", "ru", raising=False)
    monkeypatch.setattr(app, "copy_button", button, raising=False)
    monkeypatch.setattr(app, "status", Mock(), raising=False)
    monkeypatch.setattr(app, "settings", Mock(), raising=False)
    monkeypatch.setattr(app, "ui", SimpleNamespace(
        NSPasteboard=SimpleNamespace(generalPasteboard=lambda: board),
        NSPasteboardTypeString=ui.NSPasteboardTypeString,
        NSFont=ui.NSFont, NSFontWeightMedium=ui.NSFontWeightMedium,
    ))
    try:
        app.show_status("Код привязки: ABCD2345", "ABCD2345")
        assert not button.isHidden()
        button.performClick_(None)
        assert board.stringForType_(ui.NSPasteboardTypeString) == "ABCD2345"
        assert button.title() == "Код скопирован"
        app.show_status("Подключено к серверу.")
        assert button.isHidden()
        assert button.cell().representedObject() is None
    finally:
        board.releaseGlobally()
