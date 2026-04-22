#!/usr/bin/env python3
"""
Main Window - PackageGuardian GTK Application
"""

import gi
import threading
import sys
import os

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gtk, Gdk, GLib, Pango

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.scanner import (
    get_installed_packages, get_auto_installed, get_manually_installed,
    classify_packages, get_services_for_package, simulate_removal,
    get_cleanup_suggestions, format_size, get_reverse_dependencies,
    get_package_dependencies, PROTECTED_PACKAGES
)
from ui.package_detail import PackageDetailPanel
from ui.dep_tree import DepTreeDialog
from ui.cleanup_panel import CleanupPanel


class MainWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="PackageGuardian — Safe Package Manager")
        self.set_default_size(1280, 800)
        self.set_position(Gtk.WindowPosition.CENTER)

        self.all_packages = {}
        self.filtered_packages = []
        self.current_filter = 'all'
        self.search_query = ''
        self.selected_package = None

        self._build_ui()
        self._start_loading()

    def _build_ui(self):
        # Root vertical box
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(root)

        # Header bar
        header = self._build_header()
        root.pack_start(header, False, False, 0)

        # Main content area (horizontal paned)
        self.main_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.main_paned.get_style_context().add_class('main-paned')
        root.pack_start(self.main_paned, True, True, 0)

        # Left panel: sidebar + package list
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        left_box.set_size_request(420, -1)

        sidebar = self._build_sidebar()
        left_box.pack_start(sidebar, False, False, 0)

        search_bar = self._build_search_bar()
        left_box.pack_start(search_bar, False, False, 0)

        pkg_list_scroll = self._build_package_list()
        left_box.pack_start(pkg_list_scroll, True, True, 0)

        self.main_paned.pack1(left_box, False, False)

        # Right panel: detail view
        self.detail_panel = PackageDetailPanel(self)
        self.main_paned.pack2(self.detail_panel, True, False)
        self.main_paned.set_position(420)

        # Status bar
        statusbar = self._build_statusbar()
        root.pack_start(statusbar, False, False, 0)

    def _build_header(self):
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header_box.get_style_context().add_class('app-header')
        header_box.set_border_width(0)

        # Logo + title
        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        shield_label = Gtk.Label()
        shield_label.set_markup('<span font="20">🛡️</span>')
        title_box.pack_start(shield_label, False, False, 0)

        title_label = Gtk.Label()
        title_label.set_markup('<span class="app-title">PackageGuardian</span>')
        title_label.get_style_context().add_class('app-title')
        title_box.pack_start(title_label, False, False, 0)

        subtitle = Gtk.Label()
        subtitle.set_markup('<span class="app-subtitle"> — Safe Ubuntu Package Manager</span>')
        subtitle.get_style_context().add_class('app-subtitle')
        title_box.pack_start(subtitle, False, False, 0)

        header_box.pack_start(title_box, False, False, 16)

        # Spacer
        header_box.pack_start(Gtk.Label(), True, True, 0)

        # Refresh button
        refresh_btn = Gtk.Button(label="⟳  Refresh")
        refresh_btn.get_style_context().add_class('header-btn')
        refresh_btn.connect('clicked', self._on_refresh)
        header_box.pack_end(refresh_btn, False, False, 16)

        # Cleanup button
        cleanup_btn = Gtk.Button(label="🧹  Cleanup Suggestions")
        cleanup_btn.get_style_context().add_class('header-btn-accent')
        cleanup_btn.connect('clicked', self._on_cleanup)
        header_box.pack_end(cleanup_btn, False, False, 0)

        return header_box

    def _build_sidebar(self):
        sidebar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        sidebar.get_style_context().add_class('sidebar')

        categories = [
            ('all', '📦', 'All Packages'),
            ('core', '⚙️', 'Core System'),
            ('user', '👤', 'User Installed'),
            ('dependency', '🔗', 'Dependencies'),
            ('orphan', '🗑️', 'Orphans'),
        ]

        self.cat_buttons = {}
        for cat_id, icon, label in categories:
            btn = Gtk.ToggleButton()
            btn_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            icon_lbl = Gtk.Label(label=icon)
            icon_lbl.get_style_context().add_class('cat-icon')
            text_lbl = Gtk.Label(label=label)
            text_lbl.get_style_context().add_class('cat-text')
            btn_box.pack_start(icon_lbl, False, False, 0)
            btn_box.pack_start(text_lbl, False, False, 0)
            btn.add(btn_box)
            btn.get_style_context().add_class('cat-btn')
            btn.connect('clicked', self._on_category_clicked, cat_id)
            self.cat_buttons[cat_id] = btn
            sidebar.pack_start(btn, True, True, 0)

        self.cat_buttons['all'].set_active(True)
        return sidebar

    def _build_search_bar(self):
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        search_box.get_style_context().add_class('search-bar')
        search_box.set_border_width(10)

        search_icon = Gtk.Label(label='🔍')
        search_box.pack_start(search_icon, False, False, 0)

        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("Search packages by name or description...")
        self.search_entry.get_style_context().add_class('search-entry')
        self.search_entry.connect('changed', self._on_search_changed)
        search_box.pack_start(self.search_entry, True, True, 0)

        return search_box

    def _build_package_list(self):
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        # Package list store: name, version, category, risk, size, description, bg_color
        self.pkg_store = Gtk.ListStore(str, str, str, str, str, str)
        self.pkg_view = Gtk.TreeView(model=self.pkg_store)
        self.pkg_view.get_style_context().add_class('pkg-list')
        self.pkg_view.set_headers_visible(True)
        self.pkg_view.set_activate_on_single_click(True)

        # Name column
        name_renderer = Gtk.CellRendererText()
        name_renderer.set_property('ellipsize', Pango.EllipsizeMode.END)
        name_col = Gtk.TreeViewColumn("Package", name_renderer, text=0)
        name_col.set_expand(True)
        name_col.set_min_width(140)
        self.pkg_view.append_column(name_col)

        # Category column
        cat_renderer = Gtk.CellRendererText()
        cat_col = Gtk.TreeViewColumn("Type", cat_renderer, text=2)
        cat_col.set_min_width(80)
        self.pkg_view.append_column(cat_col)

        # Risk column
        risk_renderer = Gtk.CellRendererText()
        risk_col = Gtk.TreeViewColumn("Risk", risk_renderer, text=3)
        risk_col.set_min_width(60)
        self.pkg_view.append_column(risk_col)

        # Size column
        size_renderer = Gtk.CellRendererText()
        size_col = Gtk.TreeViewColumn("Size", size_renderer, text=4)
        size_col.set_min_width(65)
        self.pkg_view.append_column(size_col)

        self.pkg_view.connect('row-activated', self._on_package_selected)

        scroll.add(self.pkg_view)
        return scroll

    def _build_statusbar(self):
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.get_style_context().add_class('status-bar')
        bar.set_border_width(6)

        self.status_label = Gtk.Label(label="Loading packages...")
        self.status_label.get_style_context().add_class('status-text')
        bar.pack_start(self.status_label, False, False, 8)

        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.get_style_context().add_class('status-progress')
        self.progress_bar.set_size_request(200, -1)
        bar.pack_start(self.progress_bar, False, False, 0)

        bar.pack_start(Gtk.Label(), True, True, 0)

        self.count_label = Gtk.Label(label="")
        self.count_label.get_style_context().add_class('status-count')
        bar.pack_end(self.count_label, False, False, 8)

        return bar

    def _start_loading(self):
        self.progress_bar.set_visible(True)
        self.status_label.set_text("Scanning installed packages...")
        thread = threading.Thread(target=self._load_packages_thread, daemon=True)
        thread.start()
        GLib.timeout_add(100, self._pulse_progress)

    def _pulse_progress(self):
        if self.all_packages:
            return False
        self.progress_bar.pulse()
        return True

    def _load_packages_thread(self):
        try:
            packages = get_installed_packages()
            GLib.idle_add(self._update_status, f"Classifying {len(packages)} packages...")

            auto = get_auto_installed()
            manual = get_manually_installed()
            packages = classify_packages(packages, auto, manual)

            GLib.idle_add(self._finish_loading, packages)
        except Exception as e:
            GLib.idle_add(self._loading_error, str(e))

    def _update_status(self, msg):
        self.status_label.set_text(msg)

    def _finish_loading(self, packages):
        self.all_packages = packages
        self.progress_bar.set_visible(False)
        self._apply_filter()
        total_size = sum(p['size'] for p in packages.values())
        self.status_label.set_text(f"✅ Loaded {len(packages)} packages — Total: {format_size(total_size)}")

    def _loading_error(self, error):
        self.progress_bar.set_visible(False)
        self.status_label.set_text(f"⚠️  Error: {error}")

    def _apply_filter(self):
        if not self.all_packages:
            return

        query = self.search_query.lower()
        filtered = []

        for name, pkg in self.all_packages.items():
            # Category filter
            if self.current_filter != 'all' and pkg['category'] != self.current_filter:
                continue
            # Search filter
            if query and query not in name.lower() and query not in pkg.get('description', '').lower():
                continue
            filtered.append(pkg)

        # Sort by name
        filtered.sort(key=lambda x: x['name'])
        self.filtered_packages = filtered

        # Update list
        self.pkg_store.clear()
        for pkg in filtered:
            cat_icons = {
                'core': '⚙️ Core',
                'user': '👤 User',
                'dependency': '🔗 Dep',
                'orphan': '🗑️ Orphan',
                'unknown': '❓ Unknown',
            }
            risk_icons = {
                'HIGH': '🔴 HIGH',
                'MEDIUM': '🟡 MED',
                'LOW': '🟢 LOW',
            }
            self.pkg_store.append([
                pkg['name'],
                pkg['version'],
                cat_icons.get(pkg['category'], pkg['category']),
                risk_icons.get(pkg['risk_level'], pkg['risk_level']),
                pkg['size_display'],
                pkg.get('description', ''),
            ])

        total = len(self.all_packages)
        shown = len(filtered)
        self.count_label.set_text(f"Showing {shown} / {total} packages")

    def _on_category_clicked(self, btn, cat_id):
        if not btn.get_active():
            return
        # Deactivate other buttons
        for cid, b in self.cat_buttons.items():
            if cid != cat_id:
                b.set_active(False)
        self.current_filter = cat_id
        self._apply_filter()

    def _on_search_changed(self, entry):
        self.search_query = entry.get_text()
        self._apply_filter()

    def _on_package_selected(self, treeview, path, column):
        model = treeview.get_model()
        pkg_name = model[path][0]
        if pkg_name in self.all_packages:
            self.selected_package = pkg_name
            self.detail_panel.show_package(self.all_packages[pkg_name])

    def _on_refresh(self, btn):
        self.all_packages = {}
        self.pkg_store.clear()
        self.detail_panel.clear()
        self._start_loading()

    def _on_cleanup(self, btn):
        if not self.all_packages:
            return
        suggestions = get_cleanup_suggestions(self.all_packages)
        dialog = CleanupPanel(self, suggestions)
        dialog.run()
        dialog.destroy()
