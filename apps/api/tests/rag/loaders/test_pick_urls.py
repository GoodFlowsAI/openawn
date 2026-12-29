from app.rag.loaders.pick_urls import pick_urls
from app.rag.loaders.robots import Robots, parse_robots

HOME = "https://example.com/"


def test_500_urls_become_200_with_the_home_page_first() -> None:
    candidates = [f"https://example.com/blog/post-{n}" for n in range(499)] + [HOME]
    picked = pick_urls(candidates, HOME, HOME, Robots())
    assert len(picked.pages) == 200
    assert picked.pages[0] == HOME
    assert picked.found == 500


def test_shorter_paths_come_first() -> None:
    candidates = [
        "https://example.com/blog/2019/05/old-news",
        "https://example.com/admissions/fees",
        "https://example.com/contact",
    ]
    picked = pick_urls(candidates, HOME, HOME, Robots())
    assert picked.pages == [
        HOME,
        "https://example.com/contact",
        "https://example.com/admissions/fees",
        "https://example.com/blog/2019/05/old-news",
    ]


def test_the_home_page_is_included_even_when_the_sitemap_leaves_it_out() -> None:
    picked = pick_urls(["https://example.com/about"], HOME, HOME, Robots())
    assert picked.pages[0] == HOME


def test_other_sites_are_dropped_and_www_counts_as_the_same_site() -> None:
    candidates = [
        "https://www.example.com/about",
        "https://other.com/page",
        "https://blog.example.com/post",
        "mailto:hello@example.com",
    ]
    picked = pick_urls(candidates, HOME, HOME, Robots())
    assert picked.pages == [HOME, "https://www.example.com/about"]
    assert picked.found == 2


def test_the_same_page_twice_is_kept_once() -> None:
    candidates = ["https://example.com/about", "https://EXAMPLE.com/about#team"]
    picked = pick_urls(candidates, HOME, HOME, Robots())
    assert picked.pages == [HOME, "https://example.com/about"]


def test_files_are_skipped_as_not_web_pages() -> None:
    candidates = ["https://example.com/brochure.PDF", "https://example.com/logo.png"]
    picked = pick_urls(candidates, HOME, HOME, Robots())
    assert picked.pages == [HOME]
    assert [(s.url, s.reason) for s in picked.skipped] == [
        ("https://example.com/brochure.PDF", "not a web page"),
        ("https://example.com/logo.png", "not a web page"),
    ]


def test_pages_blocked_by_robots_txt_are_skipped() -> None:
    robots = parse_robots("User-agent: *\nDisallow: /private\n")
    picked = pick_urls(["https://example.com/private/a"], HOME, HOME, robots)
    assert picked.pages == [HOME]
    assert picked.skipped[0].reason == "blocked by robots.txt"


def test_skipped_urls_are_capped_too() -> None:
    candidates = [f"https://example.com/file-{n}.pdf" for n in range(500)]
    picked = pick_urls(candidates, HOME, HOME, Robots())
    assert len(picked.skipped) == 200
