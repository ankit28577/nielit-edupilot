"""Turn AI answers (Markdown) into a formatted PDF, including Hindi text."""

import io

import fitz  # PyMuPDF
import markdown

CSS = """
body { font-family: sans-serif; font-size: 11px; line-height: 1.4; }
h1 { color: #4c1d95; font-size: 19px; }
h2 { color: #4c1d95; font-size: 15px; }
h3, h4 { color: #be185d; font-size: 13px; }
pre { background-color: #f5f3ff; padding: 6px; font-size: 10px; white-space: pre-wrap; }
th, td { border: 1px solid #999999; padding: 4px; }
th { background-color: #ede9fe; }
"""


def make_pdf(title, text):
    converter = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    # Show any HTML tags in an answer as text instead of running them.
    converter.preprocessors.deregister("html_block")
    converter.inlinePatterns.deregister("html")

    body = f"<h1>{title}</h1>" + converter.convert(text or "")
    story = fitz.Story(html=body, user_css=CSS)

    page = fitz.paper_rect("a4")
    area = page + (45, 45, -45, -45)
    output = io.BytesIO()
    writer = fitz.DocumentWriter(output)
    more = 1

    while more:
        device = writer.begin_page(page)
        more, _ = story.place(area)
        story.draw(device)
        writer.end_page()

    writer.close()
    return output.getvalue()
