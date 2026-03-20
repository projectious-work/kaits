import reflex as rx
from reflex.plugins.sitemap import SitemapPlugin

config = rx.Config(
    app_name="kaits",
    db_url="sqlite:///kaits.db",
    disable_plugins=[SitemapPlugin],
)
