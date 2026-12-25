from app.features.crawl.usecases.read_page import read_page
from app.rag.loaders.fetch import FetchResult
from tests.features.crawl.school_site import content_page, page


def fetched(url: str, html: bytes) -> FetchResult:
    return FetchResult(url, url, "ok", http_status=200, text=html.decode())


def test_a_good_page_is_cleaned_and_chunked() -> None:
    read = read_page(fetched("https://x/page-1", content_page(1).body), None, {}, {})
    assert read.page.status == "indexed"
    assert read.page.title == "Admissions 1 | Green Valley School"
    assert read.page.content and read.page.content.startswith("# Admissions 1")
    assert read.page.content_hash
    assert read.chunks and read.chunks[0].text.startswith("# Admissions 1")


def test_a_failed_fetch_keeps_its_reason() -> None:
    result = FetchResult("https://x/gone", "https://x/gone", "failed", "http 404", 404)
    read = read_page(result, None, {}, {})
    page = read.page
    assert (page.status, page.reason, page.http_status) == ("failed", "http 404", 404)
    assert read.chunks == []


def test_too_little_text_is_skipped() -> None:
    html = page("Tiny", "<main><p>Call us.</p></main>").body
    read = read_page(fetched("https://x/tiny", html), None, {}, {})
    assert (read.page.status, read.page.reason) == ("skipped", "too little text")
    assert read.chunks == []


def test_a_copy_of_a_page_already_read_is_skipped() -> None:
    seen: dict[str, str] = {}
    read_page(fetched("https://x/page-1", content_page(1).body), None, {}, seen)
    copy = read_page(fetched("https://x/copy", content_page(1).body), None, {}, seen)
    assert (copy.page.status, copy.page.reason) == ("skipped", "same text as https://x/page-1")


def test_an_unchanged_page_is_not_chunked_again() -> None:
    first = read_page(fetched("https://x/page-1", content_page(1).body), None, {}, {})
    saved = {"https://x/page-1": first.page.content_hash or ""}
    again = read_page(fetched("https://x/page-1", content_page(1).body), None, saved, {})
    assert again.page.status == "indexed"
    assert again.page.unchanged
    assert again.chunks == []
