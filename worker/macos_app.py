"""Finder entry point. Keep Cocoa on the main thread and network I/O off it."""
import threading
from contextlib import redirect_stdout

import AppKit as ui
import Quartz
from PyObjCTools import AppHelper

from clickerfree_worker.__main__ import main
from clickerfree_worker.config import load_config
from clickerfree_worker.i18n import detect_lang, t


class StatusOutput:
    def write(self, value):
        if value.strip():
            AppHelper.callAfter(show_status, value.strip())
        return len(value)

    def flush(self):
        pass


def show_status(message, code=None):
    copy_button.cell().setRepresentedObject_(code)
    copy_button.setHidden_(code is None)
    copy_button.setTitle_(t(lang, "copy_code"))
    size = 23 if len(message) < 32 else 15
    status.setFont_(ui.NSFont.systemFontOfSize_weight_(size, ui.NSFontWeightMedium))
    status.setStringValue_(message)
    settings.setHidden_(message not in (t(lang, "enable_access"), t(lang, "accessibility")))


def run_worker():
    lang = detect_lang(configured=load_config().lang)
    with redirect_stdout(StatusOutput()):
        try:
            main(on_code=lambda message, code: AppHelper.callAfter(show_status, message, code))
        except Exception:
            print(t(lang, "connection_failed"))


def build_menu(lang):
    menu = ui.NSMenu.alloc().init()
    app_item = menu.addItemWithTitle_action_keyEquivalent_("ClickerFree", None, "")
    commands = ui.NSMenu.alloc().init()
    commands.addItemWithTitle_action_keyEquivalent_(t(lang, "quit"), "terminate:", "q")
    app_item.setSubmenu_(commands)
    # Cocoa routes these actions to the active field editor, including read-only selections.
    edit_item = menu.addItemWithTitle_action_keyEquivalent_(t(lang, "edit"), None, "")
    edit = ui.NSMenu.alloc().initWithTitle_(t(lang, "edit"))
    edit.addItemWithTitle_action_keyEquivalent_(t(lang, "copy"), "copy:", "c")
    edit.addItemWithTitle_action_keyEquivalent_(t(lang, "select_all"), "selectAll:", "a")
    edit_item.setSubmenu_(edit)
    return menu


def open_accessibility_settings():
    url = ui.NSURL.URLWithString_(
        "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
    )
    ui.NSWorkspace.sharedWorkspace().openURL_(url)


def start_when_authorized(lang, first_check=True):
    if Quartz.CGPreflightPostEventAccess():
        threading.Thread(target=run_worker, daemon=True).start()
        return

    if first_check:
        show_status(t(lang, "enable_access"))
        # Register the app with macOS before opening the permission pane.
        if not Quartz.CGRequestPostEventAccess():
            open_accessibility_settings()
    # Keep Cocoa responsive and don't start the pairing timeout while waiting.
    AppHelper.callLater(1.0, start_when_authorized, lang, False)


class Delegate(ui.NSObject):
    def copyCode_(self, sender):
        code = sender.cell().representedObject()
        if not code:
            return
        pasteboard = ui.NSPasteboard.generalPasteboard()
        pasteboard.clearContents()
        copied = pasteboard.setString_forType_(code, ui.NSPasteboardTypeString)
        sender.setTitle_(t(lang, "copied" if copied else "copy_failed"))

    def openSettings_(self, sender):
        open_accessibility_settings()

    def applicationShouldTerminateAfterLastWindowClosed_(self, app):
        return True

    def applicationDidFinishLaunching_(self, notification):
        window.center()
        window.makeKeyAndOrderFront_(None)
        app.activateIgnoringOtherApps_(True)
        AppHelper.callAfter(start_when_authorized, lang)


if __name__ == "__main__":
    app = ui.NSApplication.sharedApplication()
    app.setActivationPolicy_(ui.NSApplicationActivationPolicyRegular)
    delegate = Delegate.alloc().init()
    app.setDelegate_(delegate)
    window = ui.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        ((0, 0), (430, 278)),
        ui.NSWindowStyleMaskTitled | ui.NSWindowStyleMaskClosable | ui.NSWindowStyleMaskMiniaturizable,
        ui.NSBackingStoreBuffered, False,
    )
    window.setTitle_("ClickerFree")
    window.setReleasedWhenClosed_(False)
    window.setBackgroundColor_(ui.NSColor.colorWithSRGBRed_green_blue_alpha_(0.91, 0.98, 0.99, 1))
    icon = ui.NSImageView.alloc().initWithFrame_(((179, 188), (72, 72)))
    icon.setImage_(app.applicationIconImage())
    icon.setImageScaling_(ui.NSImageScaleProportionallyUpOrDown)
    window.contentView().addSubview_(icon)
    status = ui.NSTextField.wrappingLabelWithString_("")
    status.setFrame_(((20, 56), (390, 122)))
    status.setAlignment_(ui.NSTextAlignmentCenter)
    status.setSelectable_(True)
    status.setTextColor_(ui.NSColor.colorWithSRGBRed_green_blue_alpha_(0.14, 0.25, 0.29, 1))
    window.contentView().addSubview_(status)
    lang = detect_lang(configured=load_config().lang)
    settings = ui.NSButton.buttonWithTitle_target_action_(t(lang, "settings"), delegate, "openSettings:")
    settings.setFrame_(((40, 12), (350, 36)))
    settings.setHidden_(True)
    window.contentView().addSubview_(settings)
    copy_button = ui.NSButton.buttonWithTitle_target_action_(t(lang, "copy_code"), delegate, "copyCode:")
    copy_button.setFrame_(((70, 20), (290, 38)))
    copy_button.setHidden_(True)
    window.contentView().addSubview_(copy_button)
    app.setMainMenu_(build_menu(lang))
    AppHelper.runEventLoop()
