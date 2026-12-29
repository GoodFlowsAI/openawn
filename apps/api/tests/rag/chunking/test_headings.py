from app.rag.chunking.headings import split_by_heading

PAGE = """Intro before any heading.

# Admissions

Apply in January.

## Fees ##

Paid every quarter.

### Bus

3,000 rupees.

## Documents

```
# a comment in code, not a heading
```

#### Deep heading

Text."""


def test_sections_know_their_heading_path() -> None:
    sections = split_by_heading(PAGE)
    assert [section.headings for section in sections] == [
        (),
        ("Admissions",),
        ("Admissions", "Fees"),
        ("Admissions", "Fees", "Bus"),
        ("Admissions", "Documents"),
        ("Admissions", "Documents", "Deep heading"),
    ]


def test_each_section_starts_with_its_own_heading_line() -> None:
    sections = split_by_heading(PAGE)
    assert sections[2].text == "## Fees ##\n\nPaid every quarter."
    assert "# a comment in code, not a heading" in sections[4].text


def test_a_heading_without_a_parent_level() -> None:
    sections = split_by_heading("## Fees\n\nText\n\n# Contact\n\nCall us")
    assert [section.headings for section in sections] == [("Fees",), ("Contact",)]


def test_zero_width_joiners_are_kept() -> None:
    text = "# ഫീസ്\n\nരണ്ട് പാസ്\u200cപോർട്ട് ഫോട്ടോകൾ. می\u200cخواهم. क्\u200dष"
    joined = "\n\n".join(section.text for section in split_by_heading(text))
    assert joined == text


def test_empty_text_has_no_sections() -> None:
    assert split_by_heading("") == []
    assert split_by_heading("\n\n  \n") == []


def test_a_heading_with_no_text_of_its_own_opens_the_next_section() -> None:
    sections = split_by_heading("# Fees\n\n## Grade 1\n\n18,000 rupees")
    assert len(sections) == 1
    assert sections[0].headings == ("Fees", "Grade 1")
    assert sections[0].text == "# Fees\n\n## Grade 1\n\n18,000 rupees"
