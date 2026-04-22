#!/usr/bin/env python3
"""
Dependency Tree Dialog - Visual dependency tree for a package
"""

import gi
import threading
import sys
import os

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.scanner import get_dependency_tree, get_package_dependencies, get_reverse_dependencies


class DepTreeDialog(Gtk.Dialog):
    def __init__(self, parent, package_name: str):
        super().__init__(
            title=f"Dependency Tree — {package_name}",
            parent=parent,
            flags=Gtk.DialogFlags.MODAL
        )
        self.package_name = package_name
        self.set_default_size(700, 600)

        content = self.get_content_area()
        content.set_spacing(0)
        content.get_style_context().add_class('dep-tree-dialog')

        # Header
        header_lbl = Gtk.Label()
        header_lbl.set_markup(
            f'<span weight="bold" size="large">🌳 Dependency Tree for <tt>{package_name}</tt></span>'
        )
        header_lbl.set_margin_top(16)
        header_lbl.set_margin_bottom(8)
        content.pack_start(header_lbl, False, False, 0)

        note = Gtk.Label()
        note.set_markup('<span foreground="#718096" size="small">Packages in <b>bold</b> are installed. Tree depth limited to 3 levels.</span>')
        content.pack_start(note, False, False, 4)

        # Notebook for tabs
        notebook = Gtk.Notebook()
        notebook.set_margin_start(12)
        notebook.set_margin_end(12)
        notebook.set_margin_bottom(12)

        # Dependencies tab
        dep_scroll = Gtk.ScrolledWindow()
        dep_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.dep_tree_store = Gtk.TreeStore(str, str, bool)  # name, version/info, is_installed
        self.dep_tree_view = Gtk.TreeView(model=self.dep_tree_store)
        self.dep_tree_view.get_style_context().add_class('dep-tree-view')
        self.dep_tree_view.set_headers_visible(True)

        col_name = Gtk.TreeViewColumn("Package")
        renderer_name = Gtk.CellRendererText()
        col_name.pack_start(renderer_name, True)
        col_name.add_attribute(renderer_name, 'markup', 0)
        col_name.set_expand(True)
        self.dep_tree_view.append_column(col_name)

        col_info = Gtk.TreeViewColumn("Info")
        renderer_info = Gtk.CellRendererText()
        col_info.pack_start(renderer_info, True)
        col_info.add_attribute(renderer_info, 'text', 1)
        self.dep_tree_view.append_column(col_info)

        dep_scroll.add(self.dep_tree_view)
        notebook.append_page(dep_scroll, Gtk.Label(label="📦 Dependencies"))

        # Reverse dependencies tab
        rdep_scroll = Gtk.ScrolledWindow()
        rdep_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.rdep_list_store = Gtk.ListStore(str, str)
        rdep_view = Gtk.TreeView(model=self.rdep_list_store)

        col_rname = Gtk.TreeViewColumn("Package that depends on this")
        renderer_rname = Gtk.CellRendererText()
        col_rname.pack_start(renderer_rname, True)
        col_rname.add_attribute(renderer_rname, 'text', 0)
        col_rname.set_expand(True)
        rdep_view.append_column(col_rname)

        col_rinfo = Gtk.TreeViewColumn("Note")
        renderer_rinfo = Gtk.CellRendererText()
        col_rinfo.pack_start(renderer_rinfo, True)
        col_rinfo.add_attribute(renderer_rinfo, 'text', 1)
        rdep_view.append_column(col_rinfo)

        rdep_scroll.add(rdep_view)
        notebook.append_page(rdep_scroll, Gtk.Label(label="⬆️ Reverse Dependencies"))

        content.pack_start(notebook, True, True, 0)

        # Loading label
        self.loading_lbl = Gtk.Label(label="⏳ Loading dependency tree...")
        content.pack_start(self.loading_lbl, False, False, 8)

        self.add_button("Close", Gtk.ResponseType.CLOSE)
        self.show_all()

        # Load in background
        threading.Thread(target=self._load_tree, daemon=True).start()

    def _load_tree(self):
        tree = get_dependency_tree(self.package_name, depth=3)
        rdeps = get_reverse_dependencies(self.package_name)
        GLib.idle_add(self._populate_tree, tree, rdeps)

    def _populate_tree(self, tree: dict, rdeps: list):
        self.loading_lbl.set_text("")

        def add_node(parent_iter, node, depth=0):
            if depth > 3:
                return
            name = node['name']
            truncated = node.get('truncated', False)
            display = f'<b>{name}</b>' if depth == 0 else name
            if truncated:
                display += ' <span foreground="#718096">(…)</span>'

            info = "root" if depth == 0 else f"depth {depth}"
            it = self.dep_tree_store.append(parent_iter, [display, info, True])

            for child in node.get('children', []):
                add_node(it, child, depth + 1)

        add_node(None, tree)
        self.dep_tree_view.expand_to_path(Gtk.TreePath.new_first())

        # Populate reverse deps
        for rdep in rdeps:
            self.rdep_list_store.append([rdep, "depends on this package"])

        if not rdeps:
            self.rdep_list_store.append(["(none)", "Nothing depends on this package"])

        self.show_all()
