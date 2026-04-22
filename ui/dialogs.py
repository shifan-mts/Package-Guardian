#!/usr/bin/env python3
"""
Dialogs - Warning and confirmation dialogs for risky actions
"""

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk


class ConfirmRemovalDialog(Gtk.Dialog):
    """
    Shows a risk-aware confirmation dialog before uninstalling a package.
    """
    def __init__(self, parent, package_name: str, risk_level: str):
        super().__init__(
            title="Confirm Package Removal",
            parent=parent,
            flags=Gtk.DialogFlags.MODAL
        )
        self.set_default_size(460, 300)
        self.package_name = package_name
        self.risk_level = risk_level

        content = self.get_content_area()
        content.set_spacing(0)

        # Risk color banner
        risk_configs = {
            'HIGH': ('#e53e3e', '🔴', 'HIGH RISK', 'This package is critical to your system. Removing it may cause system instability or boot failures.'),
            'MEDIUM': ('#d69e2e', '🟡', 'MEDIUM RISK', 'This package has other packages depending on it. Removal may break software functionality.'),
            'LOW': ('#38a169', '🟢', 'LOW RISK', 'This package appears safe to remove. It has no critical dependents.'),
        }

        color, emoji, label, description = risk_configs.get(risk_level, risk_configs['LOW'])

        # Banner
        banner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        banner.set_border_width(16)
        banner.get_style_context().add_class(f'risk-banner-{risk_level.lower()}')

        banner_icon = Gtk.Label()
        banner_icon.set_markup(f'<span font="28">{emoji}</span>')
        banner.pack_start(banner_icon, False, False, 0)

        banner_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        risk_lbl = Gtk.Label()
        risk_lbl.set_markup(f'<span weight="bold" size="large">{label}</span>')
        risk_lbl.set_xalign(0)
        banner_text.pack_start(risk_lbl, False, False, 0)

        desc_lbl = Gtk.Label(label=description)
        desc_lbl.set_xalign(0)
        desc_lbl.set_line_wrap(True)
        banner_text.pack_start(desc_lbl, False, False, 0)

        banner.pack_start(banner_text, True, True, 0)
        content.pack_start(banner, False, False, 0)

        # Package name
        pkg_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        pkg_box.set_border_width(16)

        pkg_lbl = Gtk.Label()
        pkg_lbl.set_markup(
            f'You are about to remove:\n\n<span weight="bold" size="x-large" font_family="monospace">{package_name}</span>'
        )
        pkg_lbl.set_justify(Gtk.Justification.CENTER)
        pkg_box.pack_start(pkg_lbl, False, False, 0)

        note_lbl = Gtk.Label()
        note_lbl.set_markup(
            '<span foreground="#718096" size="small">Note: PackageGuardian will show you the command to run.\n'
            'It does not execute removal automatically.</span>'
        )
        note_lbl.set_justify(Gtk.Justification.CENTER)
        pkg_box.pack_start(note_lbl, False, False, 8)

        content.pack_start(pkg_box, True, True, 0)

        # Add buttons
        self.add_button("Cancel", Gtk.ResponseType.CANCEL)
        proceed_btn = self.add_button("Show Removal Command", Gtk.ResponseType.ACCEPT)
        proceed_btn.get_style_context().add_class('destructive-action')

        self.show_all()
