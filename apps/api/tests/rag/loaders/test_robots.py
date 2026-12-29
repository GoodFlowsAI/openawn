from app.rag.loaders.robots import Robots, parse_robots

ROBOTS = """
User-agent: *
Disallow: /admin

User-agent: OpenAwnBot
Disallow: /private
Disallow: /admin

Sitemap: https://example.com/maps/main.xml
Sitemap: https://example.com/maps/news.xml
"""


def test_rules_for_our_bot_are_obeyed() -> None:
    robots = parse_robots(ROBOTS)
    assert not robots.allows("https://example.com/private/report")
    assert not robots.allows("https://example.com/admin")
    assert robots.allows("https://example.com/fees")


def test_rules_for_every_bot_apply_when_none_name_us() -> None:
    robots = parse_robots("User-agent: *\nDisallow: /cart\n")
    assert not robots.allows("https://example.com/cart")
    assert robots.allows("https://example.com/")


def test_sitemap_lines_are_read() -> None:
    assert parse_robots(ROBOTS).sitemaps == [
        "https://example.com/maps/main.xml",
        "https://example.com/maps/news.xml",
    ]


def test_no_robots_file_allows_everything() -> None:
    assert Robots().allows("https://example.com/anything")
