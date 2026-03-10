import reflex as rx

config = rx.Config(
    app_name="kaits",
    db_url="sqlite:///kaits.db",
    disable_plugins=["reflex.plugins.sitemap.SitemapPlugin"],
)
