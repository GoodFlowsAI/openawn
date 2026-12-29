"""The benchmark script on the local fixture site, with fake vectors."""

import re
import time

import pytest

from app.rag.loaders.url_safety import UrlRefusedError
from scripts.bench_import import main
from tests.features.crawl.school_site import school_site


def test_the_benchmark_prints_every_stage(capsys: pytest.CaptureFixture[str]) -> None:
    with school_site(pages=199, delay=0.05) as site:
        started = time.monotonic()
        assert main([site.url, "--allow-local"]) == 0
        seconds = time.monotonic() - started
    output = capsys.readouterr().out
    for stage in ["find pages", "fetch", "clean", "chunk", "embed", "total"]:
        assert stage in output
    assert re.search(r"pages fetched\s+200\n", output)
    assert seconds < 120


def test_a_local_address_is_refused_without_the_flag() -> None:
    with school_site(pages=1) as site, pytest.raises(UrlRefusedError):
        main([site.url])
