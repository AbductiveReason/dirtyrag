"""DirtyRAG Bridge — CTFd plugin that injects the DirtyRAG dark theme."""

from CTFd.plugins import register_plugin_assets_directory, register_plugin_stylesheet


def load(app):
    register_plugin_assets_directory(
        app, base_path="/plugins/dirtyrag_bridge/assets/"
    )
    register_plugin_stylesheet("/plugins/dirtyrag_bridge/assets/dirtyrag-theme.css")
