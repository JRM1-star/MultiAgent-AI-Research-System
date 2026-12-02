from export import markdown_to_pdf

MD = """# Title
## Introduction
Smart quotes \u201chello\u201d \u2014 and an emoji \U0001F525 plus **bold** text.

- bullet one with [link](https://example.com/a)
- bullet two

---
1. numbered line
Sources: https://example.com/""" + "a" * 300


def test_pdf_is_generated_from_messy_markdown():
    pdf = markdown_to_pdf(MD, title="Report \u2013 test")
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000


def test_empty_markdown_still_valid_pdf():
    assert markdown_to_pdf("").startswith(b"%PDF")