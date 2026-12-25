from pathlib import Path

PAGES = Path(__file__).parent / "pages"


def read_page(name: str) -> str:
    return (PAGES / name).read_text(encoding="utf-8")
