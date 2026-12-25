import pytest

from app.features.crawl.domain.site_name import name_from_title


@pytest.mark.parametrize(
    ("title", "name"),
    [
        ("Home | Green Valley School", "Green Valley School"),
        ("Green Valley School | Best CBSE school in Kochi", "Green Valley School"),
        ("Kerala home cooking in Kochi – Amma's Kitchen", "Amma's Kitchen"),
        ("Welcome - Dr. Rao's Dental Clinic", "Dr. Rao's Dental Clinic"),
        ("ഗ്രീൻ വാലി സ്കൂൾ | ഹോം", "ഗ്രീൻ വാലി സ്കൂൾ"),
        ("الصفحة الرئيسية - مدرسة الوادي الأخضر", "مدرسة الوادي الأخضر"),
        ("होम | ग्रीन वैली स्कूल", "ग्रीन वैली स्कूल"),
        ("Acme-Tools", "Acme-Tools"),  # a hyphen inside a name is not a separator
        ("Home", "example.com"),
        (None, "example.com"),
    ],
)
def test_name_from_title(title: str | None, name: str) -> None:
    assert name_from_title(title, "https://www.example.com/") == name
