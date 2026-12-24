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
