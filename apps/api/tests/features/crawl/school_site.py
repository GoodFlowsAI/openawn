"""A fixture school website for import tests, served on 127.0.0.1.

    with school_site(pages=199) as site: ...

Home page plus `pages` content pages in the sitemap, and on request the awkward
cases: a PDF, a page blocked by robots.txt, a 404, a page with too little text and a
copy of another page.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from tests.rag.fixture_site import FixtureSite, Response, page, serve, sitemap, text

TOPICS = ["fees", "admissions", "school bus", "uniform", "exams", "library", "sports", "canteen"]


def content_page(n: int) -> Response:
    topic = TOPICS[n % len(TOPICS)]
    paragraphs = "".join(
        f"<p>Section {k} of page {n}: the {topic} rules at Green Valley School apply to every "
        f"student from grade one to grade twelve, and parents can ask the office about the "
        f"{topic} details for page {n} on any working day between nine and four.</p>"
        for k in range(3)
    )
    return page(f"{topic.title()} {n} | Green Valley School", f"<main>{paragraphs}</main>")


def home_page() -> Response:
    body = (
        "<main><p>Green Valley School in Kochi teaches students from grade one to grade "
        "twelve. We follow the CBSE syllabus, run a school bus on every route in the city, "
        "and keep our library open every working day. Read about fees, admissions, the "
        "uniform and exams on the pages below, or call the office between nine and four "
        "on any working day.</p></main>"
    )
    return page("Home | Green Valley School", body)


@contextmanager
def school_site(pages: int, awkward: bool = False, delay: float = 0.0) -> Iterator[FixtureSite]:
    routes = {"/": home_page(), "/robots.txt": text("User-agent: *\nDisallow: /private/\n")}
    paths = [f"/page-{n}" for n in range(1, pages + 1)]
    for n, path in enumerate(paths, start=1):
        routes[path] = content_page(n)
    if awkward:
        routes["/prospectus.pdf"] = Response(b"%PDF-1.4", content_type="application/pdf")
        routes["/private/staff"] = content_page(9999)
        routes["/tiny"] = page("Tiny", "<main><p>Call us.</p></main>")
        routes["/copy-of-page-1"] = content_page(1)
        paths += ["/prospectus.pdf", "/private/staff", "/gone", "/tiny", "/copy-of-page-1"]
    for response in routes.values():
        response.delay = delay
    with serve(routes) as site:
        site.routes["/sitemap.xml"] = sitemap([site.url + "/"] + [site.url + p for p in paths])
        yield site
