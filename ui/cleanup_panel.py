#!/usr/bin/env python3
"""
Cleanup Panel - Shows cleanup suggestions and recommendations
"""

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

from backend.scanner import format_size


class CleanupPanel(Gtk.Dialog):
    def __init__(self, parent, suggestions: list):
        super().__init__(
            title="🧹 Cleanup Suggestions",
            parent=parent,
            flags=Gtk.DialogFlags.MODAL
        )
        self.set_default_size(640, 520)

        content = self.get_content_area()
        content.get_style_context().add_class('cleanup-dialog')

        # Header
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        header.set_border_width(20)

        title_lbl = Gtk.Label()
        title_lbl.set_markup('<span weight="bold" size="x-large">🧹 Cleanup Suggestions</span>')
        title_lbl.set_xalign(0)
        header.pack_start(title_lbl, False, False, 0)

        sub_lbl = Gtk.Label()
        sub_lbl.set_markup('<span foreground="#718096">Review these suggestions carefully before taking action.</span>')
        sub_lbl.set_xalign(0)
        header.pack_start(sub_lbl, False, False, 0)

        content.pack_start(header, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_border_width(16)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)

        if not suggestions:
            empty_lbl = Gtk.Label()
            empty_lbl.set_markup(
                '<span size="large">✅ Your system looks clean!\n\n'
                'No cleanup suggestions found.</span>'
            )
            empty_lbl.set_justify(Gtk.Justification.CENTER)
            box.pack_start(empty_lbl, True, True, 40)
        else:
            total_size = sum(s.get('total_size', 0) for s in suggestions)
            summary = Gtk.Label()
            summary.set_markup(
                f'<span weight="bold">Potential savings: {format_size(total_size)}</span>'
                f' across {len(suggestions)} category(ies)'
            )
            summary.set_xalign(0)
            box.pack_start(summary, False, False, 0)

            for suggestion in suggestions:
                card = self._build_suggestion_card(suggestion)
                box.pack_start(card, False, False, 0)

        scroll.add(box)
        content.pack_start(scroll, True, True, 0)

        # Command suggestion
        cmd_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        cmd_box.set_border_width(16)

        cmd_lbl = Gtk.Label()
        cmd_lbl.set_markup('<span weight="bold">💡 Quick Cleanup Command:</span>')
        cmd_lbl.set_xalign(0)
        cmd_box.pack_start(cmd_lbl, False, False, 0)

        cmd_entry = Gtk.Entry()
        cmd_entry.set_text("sudo apt-get autoremove && sudo apt-get autoclean")
        cmd_entry.set_editable(False)
        cmd_entry.get_style_context().add_class('cmd-entry')
        cmd_box.pack_start(cmd_entry, False, False, 0)

        cmd_note = Gtk.Label()
        cmd_note.set_markup('<span foreground="#718096" size="small">Run this in a terminal to remove unused dependencies and clean cache.</span>')
        cmd_note.set_xalign(0)
        cmd_box.pack_start(cmd_note, False, False, 0)

        content.pack_start(cmd_box, False, False, 0)

        self.add_button("Close", Gtk.ResponseType.CLOSE)
        self.show_all()

    def _build_suggestion_card(self, suggestion: dict) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.get_style_context().add_class('suggestion-card')
        card.set_border_width(12)

        # Title row
        title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        title_lbl = Gtk.Label()
        title_lbl.set_markup(f'<span weight="bold">{suggestion["title"]}</span>')
        title_lbl.set_xalign(0)
        title_row.pack_start(title_lbl, True, True, 0)

        size_lbl = Gtk.Label()
        size_lbl.set_markup(
            f'<span foreground="#38a169" weight="bold">💾 {format_size(suggestion.get("total_size", 0))}</span>'
        )
        title_row.pack_end(size_lbl, False, False, 0)

        risk = suggestion.get('risk', 'LOW')
        risk_lbl = Gtk.Label()
        risk_colors = {'LOW': '#38a169', 'MEDIUM': '#d69e2e', 'HIGH': '#e53e3e'}
        risk_lbl.set_markup(
            f'<span foreground="{risk_colors.get(risk, "#38a169")}" weight="bold">{risk}</span>'
        )
        title_row.pack_end(risk_lbl, False, False, 8)

        card.pack_start(title_row, False, False, 0)

        # Description
        desc_lbl = Gtk.Label(label=suggestion.get('description', ''))
        desc_lbl.set_xalign(0)
        desc_lbl.get_style_context().add_class('muted-label')
        card.pack_start(desc_lbl, False, False, 0)

        # Package list
        pkgs = suggestion.get('packages', [])
        if pkgs:
            pkgs_lbl = Gtk.Label()
            pkg_list = ', '.join(pkgs[:10])
            if len(pkgs) > 10:
                pkg_list += f' ... +{len(pkgs) - 10} more'
            pkgs_lbl.set_markup(f'<span font_family="monospace" size="small">{pkg_list}</span>')
            pkgs_lbl.set_xalign(0)
            pkgs_lbl.set_line_wrap(True)
            card.pack_start(pkgs_lbl, False, False, 0)

        return card
