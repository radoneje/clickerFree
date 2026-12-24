"""Finder layout used by dmgbuild."""
format = "UDZO"
files = [defines["app"]]
symlinks = {"Applications": "/Applications"}
icon = "worker/ClickerFree.icns"
window_rect = ((220, 160), (560, 280))
icon_size = 112
text_size = 14
icon_locations = {"ClickerFree.app": (144, 128), "Applications": (416, 128)}
show_toolbar = False
show_status_bar = False
show_pathbar = False
show_sidebar = False
default_view = "icon-view"
