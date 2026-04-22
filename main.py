#!/usr/bin/env python3
"""
PackageGuardian - Safe Ubuntu Package Manager
Main entry point
"""

import sys
import os
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow

def main():
    # Load CSS
    css_provider = Gtk.CssProvider()
    css_file = os.path.join(os.path.dirname(__file__), 'assets', 'style.css')
    css_provider.load_from_path(css_file)
    
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(),
        css_provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    win = MainWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()

if __name__ == "__main__":
    main()
