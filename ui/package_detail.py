#!/usr/bin/env python3
"""
Package Detail Panel - Shows detailed info for a selected package
"""

import gi
import threading
import sys
import os

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib, Pango

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.scanner import (
    get_services_for_package, simulate_removal, get_reverse_dependencies,
    get_package_dependencies, PROTECTED_PACKAGES, format_size
)


class PackageDetailPanel(Gtk.Box):
    def __init__(self, parent_window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.parent_window = parent_window
        self.current_pkg = None
        self.get_style_context().add_class('detail-panel')
        self._build_empty_state()

    def _build_empty_state(self):
        self._clear_children()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)

        icon = Gtk.Label()
        icon.set_markup('<span font="48">📦</span>')
        box.pack_start(icon, False, False, 0)

        label = Gtk.Label()
        label.set_markup('<span class="empty-title">Select a package to view details</span>')
        label.get_style_context().add_class('empty-title')
        box.pack_start(label, False, False, 0)

        sub = Gtk.Label()
        sub.set_markup('<span class="empty-sub">Browse packages on the left panel</span>')
        sub.get_style_context().add_class('empty-sub')
        box.pack_start(sub, False, False, 0)

        self.pack_start(box, True, True, 0)
        self.show_all()

    def _clear_children(self):
        for child in self.get_children():
            self.remove(child)

    def clear(self):
        self._build_empty_state()

    def show_package(self, pkg: dict):
        self.current_pkg = pkg
        self._clear_children()
        self._build_detail_view(pkg)
        self.show_all()

    def _build_detail_view(self, pkg: dict):
        # Scrollable content
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_border_width(24)

        # Package header
        header = self._build_pkg_header(pkg)
        content.pack_start(header, False, False, 0)

        # Info grid
        info_section = self._build_section("📋 Package Information")
        content.pack_start(info_section, False, False, 16)
        info_grid = self._build_info_grid(pkg)
        content.pack_start(info_grid, False, False, 0)

        # Services section
        svc_section = self._build_section("⚙️ Associated Services")
        content.pack_start(svc_section, False, False, 16)
        self.svc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.svc_box.pack_start(Gtk.Label(label="Loading services..."), False, False, 4)
        content.pack_start(self.svc_box, False, False, 0)

        # Dependencies section
        dep_section = self._build_section("🔗 Dependencies")
        content.pack_start(dep_section, False, False, 16)
        self.dep_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.dep_box.pack_start(Gtk.Label(label="Loading dependencies..."), False, False, 4)
        content.pack_start(self.dep_box, False, False, 0)

        # Reverse dependencies
        rdep_section = self._build_section("⬆️ Reverse Dependencies (what depends on this)")
        content.pack_start(rdep_section, False, False, 16)
        self.rdep_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.rdep_box.pack_start(Gtk.Label(label="Loading..."), False, False, 4)
        content.pack_start(self.rdep_box, False, False, 0)

        # Removal simulation section
        rm_section = self._build_section("🧪 Removal Impact Simulation")
        content.pack_start(rm_section, False, False, 16)
        self.sim_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        if pkg.get('is_protected'):
            warn = Gtk.Label()
            warn.set_markup(
                '<span foreground="#e53e3e" weight="bold">🛡️ PROTECTED PACKAGE — Cannot be removed safely</span>'
            )
            warn.set_xalign(0)
            self.sim_box.pack_start(warn, False, False, 4)
        else:
            sim_btn = Gtk.Button(label="▶  Run Removal Simulation")
            sim_btn.get_style_context().add_class('sim-btn')
            sim_btn.connect('clicked', self._on_simulate_removal, pkg['name'])
            self.sim_box.pack_start(sim_btn, False, False, 0)

        self.sim_result_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.sim_box.pack_start(self.sim_result_box, False, False, 0)
        content.pack_start(self.sim_box, False, False, 0)

        # Action buttons
        actions = self._build_action_buttons(pkg)
        content.pack_start(actions, False, False, 24)

        scroll.add(content)
        self.pack_start(scroll, True, True, 0)

        # Load async data
        threading.Thread(target=self._load_pkg_details, args=(pkg['name'],), daemon=True).start()

    def _build_pkg_header(self, pkg: dict) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        box.get_style_context().add_class('pkg-header')
        box.set_border_width(16)

        # Icon / emoji based on category
        cat_icons = {'core': '⚙️', 'user': '👤', 'dependency': '🔗', 'orphan': '🗑️'}
        icon_char = cat_icons.get(pkg['category'], '📦')

        icon_lbl = Gtk.Label()
        icon_lbl.set_markup(f'<span font="36">{icon_char}</span>')
        box.pack_start(icon_lbl, False, False, 0)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        name_lbl = Gtk.Label()
        name_lbl.set_markup(f'<span class="pkg-name-large" weight="bold" size="xx-large">{pkg["name"]}</span>')
        name_lbl.set_xalign(0)
        right.pack_start(name_lbl, False, False, 0)

        ver_lbl = Gtk.Label()
        ver_lbl.set_markup(f'<span class="pkg-version" foreground="#718096">v{pkg["version"]}</span>')
        ver_lbl.set_xalign(0)
        right.pack_start(ver_lbl, False, False, 0)

        desc_lbl = Gtk.Label(label=pkg.get('description', 'No description available'))
        desc_lbl.set_xalign(0)
        desc_lbl.set_line_wrap(True)
        desc_lbl.set_max_width_chars(60)
        desc_lbl.get_style_context().add_class('pkg-description')
        right.pack_start(desc_lbl, False, False, 4)

        box.pack_start(right, True, True, 0)

        # Risk badge
        risk = pkg.get('risk_level', 'LOW')
        risk_colors = {'HIGH': '#e53e3e', 'MEDIUM': '#d69e2e', 'LOW': '#38a169'}
        risk_badge = Gtk.Label()
        risk_badge.set_markup(f'<span foreground="white" weight="bold"> {risk} </span>')
        risk_badge.get_style_context().add_class(f'risk-badge-{risk.lower()}')
        box.pack_end(risk_badge, False, False, 0)

        return box

    def _build_section(self, title: str) -> Gtk.Widget:
        lbl = Gtk.Label()
        lbl.set_markup(f'<span weight="bold" size="large">{title}</span>')
        lbl.set_xalign(0)
        lbl.get_style_context().add_class('section-header')
        return lbl

    def _build_info_grid(self, pkg: dict) -> Gtk.Widget:
        grid = Gtk.Grid()
        grid.set_column_spacing(16)
        grid.set_row_spacing(8)
        grid.get_style_context().add_class('info-grid')

        fields = [
            ("Version", pkg.get('version', 'Unknown')),
            ("Installed Size", pkg.get('size_display', 'Unknown')),
            ("Install Date", pkg.get('install_date', 'Unknown')),
            ("Section", pkg.get('section', 'Unknown')),
            ("Priority", pkg.get('priority', 'Unknown')),
            ("Category", pkg.get('category', 'Unknown').title()),
            ("Protected", "Yes 🛡️" if pkg.get('is_protected') else "No"),
            ("Essential", "Yes ⚠️" if pkg.get('is_essential') else "No"),
        ]

        for i, (label, value) in enumerate(fields):
            row, col = divmod(i, 2)
            key_lbl = Gtk.Label()
            key_lbl.set_markup(f'<span foreground="#718096" weight="bold">{label}:</span>')
            key_lbl.set_xalign(0)
            grid.attach(key_lbl, col * 2, row, 1, 1)

            val_lbl = Gtk.Label(label=str(value))
            val_lbl.set_xalign(0)
            grid.attach(val_lbl, col * 2 + 1, row, 1, 1)

        return grid

    def _load_pkg_details(self, pkg_name: str):
        """Load deps and services in background thread."""
        services = get_services_for_package(pkg_name)
        deps = get_package_dependencies(pkg_name)
        rdeps = get_reverse_dependencies(pkg_name)

        GLib.idle_add(self._update_services, services)
        GLib.idle_add(self._update_deps, deps, rdeps)

    def _update_services(self, services):
        for child in self.svc_box.get_children():
            self.svc_box.remove(child)

        if not services:
            lbl = Gtk.Label(label="No systemd services associated with this package")
            lbl.set_xalign(0)
            lbl.get_style_context().add_class('muted-label')
            self.svc_box.pack_start(lbl, False, False, 4)
        else:
            for svc in services:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
                status_icon = "🟢" if svc['active'] else "🔴"
                enabled_icon = "⚡" if svc['enabled'] else "○"
                lbl = Gtk.Label()
                lbl.set_markup(
                    f'{status_icon} <b>{svc["name"]}</b> '
                    f'<span foreground="#718096">({enabled_icon} {"enabled" if svc["enabled"] else "disabled"})</span>'
                )
                lbl.set_xalign(0)
                row.pack_start(lbl, False, False, 0)
                self.svc_box.pack_start(row, False, False, 2)

        self.svc_box.show_all()

    def _update_deps(self, deps, rdeps):
        # Dependencies
        for child in self.dep_box.get_children():
            self.dep_box.remove(child)

        if not deps:
            lbl = Gtk.Label(label="No dependencies")
            lbl.set_xalign(0)
            lbl.get_style_context().add_class('muted-label')
            self.dep_box.pack_start(lbl, False, False, 4)
        else:
            flow = Gtk.FlowBox()
            flow.set_max_children_per_line(4)
            flow.set_selection_mode(Gtk.SelectionMode.NONE)
            for dep in deps[:30]:
                chip = Gtk.Label()
                chip.set_markup(f'<span class="dep-chip">{dep}</span>')
                chip.get_style_context().add_class('dep-chip')
                flow.add(chip)
            self.dep_box.pack_start(flow, False, False, 0)

        self.dep_box.show_all()

        # Reverse dependencies
        for child in self.rdep_box.get_children():
            self.rdep_box.remove(child)

        if not rdeps:
            lbl = Gtk.Label(label="Nothing depends on this package (safe to remove)")
            lbl.set_xalign(0)
            lbl.get_style_context().add_class('muted-label')
            self.rdep_box.pack_start(lbl, False, False, 4)
        else:
            warn_lbl = Gtk.Label()
            warn_lbl.set_markup(
                f'<span foreground="#d69e2e" weight="bold">⚠️  {len(rdeps)} package(s) depend on this:</span>'
            )
            warn_lbl.set_xalign(0)
            self.rdep_box.pack_start(warn_lbl, False, False, 4)

            flow = Gtk.FlowBox()
            flow.set_max_children_per_line(4)
            flow.set_selection_mode(Gtk.SelectionMode.NONE)
            for dep in rdeps[:20]:
                chip = Gtk.Label()
                chip.get_style_context().add_class('rdep-chip')
                chip.set_markup(f'<span>{dep}</span>')
                flow.add(chip)
            self.rdep_box.pack_start(flow, False, False, 0)

        self.rdep_box.show_all()

    def _on_simulate_removal(self, btn, pkg_name):
        btn.set_label("⏳ Simulating...")
        btn.set_sensitive(False)

        def run_sim():
            result = simulate_removal(pkg_name)
            GLib.idle_add(self._show_sim_result, result, btn)

        threading.Thread(target=run_sim, daemon=True).start()

    def _show_sim_result(self, result, btn):
        btn.set_label("▶  Run Again")
        btn.set_sensitive(True)

        # Clear previous results
        for child in self.sim_result_box.get_children():
            self.sim_result_box.remove(child)

        if result.get('error'):
            err_lbl = Gtk.Label()
            err_lbl.set_markup(f'<span foreground="#e53e3e">Error: {result["error"][:200]}</span>')
            err_lbl.set_xalign(0)
            self.sim_result_box.pack_start(err_lbl, False, False, 4)
            self.sim_result_box.show_all()
            return

        # Risk level indicator
        risk = result['risk_level']
        risk_colors = {'HIGH': '#e53e3e', 'MEDIUM': '#d69e2e', 'LOW': '#38a169'}
        risk_emojis = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}
        color = risk_colors.get(risk, '#38a169')

        risk_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        risk_box.get_style_context().add_class('risk-result-box')
        risk_box.set_border_width(12)

        risk_lbl = Gtk.Label()
        risk_lbl.set_markup(
            f'<span foreground="{color}" weight="bold" size="large">{risk_emojis[risk]} Risk Level: {risk}</span>'
        )
        risk_lbl.set_xalign(0)
        risk_box.pack_start(risk_lbl, False, False, 0)

        space_lbl = Gtk.Label()
        space_lbl.set_markup(
            f'<span foreground="#38a169">  💾 Will free: {result["disk_freed_display"]}</span>'
        )
        risk_box.pack_start(space_lbl, False, False, 0)

        self.sim_result_box.pack_start(risk_box, False, False, 8)

        # Risk reasons
        for reason in result.get('risk_reasons', []):
            r_lbl = Gtk.Label()
            r_lbl.set_markup(f'<span foreground="{color}">• {reason}</span>')
            r_lbl.set_xalign(0)
            self.sim_result_box.pack_start(r_lbl, False, False, 2)

        # Packages to be removed
        removed = result.get('packages_removed', [])
        if removed:
            removed_lbl = Gtk.Label()
            removed_lbl.set_markup(
                f'<span weight="bold">📦 Packages to be removed ({len(removed)}):</span>'
            )
            removed_lbl.set_xalign(0)
            self.sim_result_box.pack_start(removed_lbl, False, False, 8)

            pkgs_text = Gtk.Label(label=', '.join(removed[:20]))
            pkgs_text.set_xalign(0)
            pkgs_text.set_line_wrap(True)
            pkgs_text.get_style_context().add_class('muted-label')
            self.sim_result_box.pack_start(pkgs_text, False, False, 2)

        self.sim_result_box.show_all()

    def _build_action_buttons(self, pkg: dict) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_border_width(8)

        if not pkg.get('is_protected'):
            uninstall_btn = Gtk.Button(label="🗑️  Uninstall Package")
            uninstall_btn.get_style_context().add_class('uninstall-btn')
            uninstall_btn.connect('clicked', self._on_uninstall, pkg['name'], pkg['risk_level'])
            box.pack_start(uninstall_btn, False, False, 0)

        dep_tree_btn = Gtk.Button(label="🌳  View Dependency Tree")
        dep_tree_btn.get_style_context().add_class('action-btn')
        dep_tree_btn.connect('clicked', self._on_show_dep_tree, pkg['name'])
        box.pack_start(dep_tree_btn, False, False, 0)

        return box

    def _on_uninstall(self, btn, pkg_name, risk_level):
        """Show confirmation dialog before uninstalling."""
        from ui.dialogs import ConfirmRemovalDialog
        dialog = ConfirmRemovalDialog(self.parent_window, pkg_name, risk_level)
        response = dialog.run()
        dialog.destroy()

        if response == Gtk.ResponseType.ACCEPT:
            self._execute_removal(pkg_name)

    def _execute_removal(self, pkg_name: str):
        """Execute the actual removal (requires sudo)."""
        import subprocess
        dialog = Gtk.MessageDialog(
            parent=self.parent_window,
            flags=Gtk.DialogFlags.MODAL,
            type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text="Package Removal"
        )
        dialog.format_secondary_text(
            f"To remove '{pkg_name}', run in terminal:\n\n"
            f"  sudo apt-get remove {pkg_name}\n\n"
            "PackageGuardian does not execute removal directly for safety.\n"
            "Please run this command in a terminal."
        )
        dialog.run()
        dialog.destroy()

    def _on_show_dep_tree(self, btn, pkg_name):
        from ui.dep_tree import DepTreeDialog
        dialog = DepTreeDialog(self.parent_window, pkg_name)
        dialog.run()
        dialog.destroy()
