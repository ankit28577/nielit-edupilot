"""Turn lecture notes into a PowerPoint with examples and pictures."""

import html
import io
import json
import re
from urllib.parse import urlsplit

import requests
import streamlit as st
from google import genai
from google.genai import types
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from core.gemini_client import generate_response

PURPLE = RGBColor(76, 29, 149)
PINK = RGBColor(190, 24, 93)
DARK = RGBColor(30, 27, 75)
WHITE = RGBColor(255, 255, 255)
SOFT = RGBColor(245, 243, 255)
AMBER = RGBColor(251, 191, 36)
HEADERS = {"User-Agent": "NIELIT-EduPilot/1.0 (https://github.com/ankit28577/nielit-edupilot)"}


def plan_slides(topic, notes, language, total=20):
    count = max(total - 2, 1)  # cover and agenda are added separately
    prompt = f"""
You are an experienced teacher preparing a detailed classroom presentation.

TOPIC: {topic}
LANGUAGE OF SLIDE TEXT: {language}

LECTURE NOTES:
{notes}

Return ONLY valid JSON in this form:
{{"slides": [{{"title": "...", "bullets": ["..."], "example": "...",
"code": "", "flow": ["..."], "table": [], "notes": "...",
"image_query": "..."}}]}}

Rules:
- Exactly {count} slides. Start with the introduction and end with a summary.
  In between, mostly concept slides explaining how and why, with worked
  examples. If there is room, also include learning objectives, key terms,
  real-life applications, common mistakes, a class activity, and a quiz
  with answers.
- "bullets": exactly 5 complete, informative sentences, each 70 to 110 characters.
- Use your subject knowledge to add depth beyond the notes. Never repeat
  the same point on two slides.
- "example": one concrete example, under 180 characters.
- "code": only if the topic needs it, at most 6 short lines, else "".
  When code is given, leave "example" as "".
- "flow": 3 to 5 steps of 1 to 4 words showing a process or relationship.
  Give it on every concept slide.
- "table": only for a comparison slide, as rows of 2 or 3 short cells with a
  header row, at most 6 rows. Otherwise [].
- "notes": 3 to 5 sentences the teacher can say aloud.
- "image_query": 2 or 3 specific ENGLISH words naming a visible thing on this
  slide, such as "computer keyboard" or "LibreOffice Writer screenshot".
  Never use vague words like "tools", "basics" or "concept".
- Plain text only, no markdown.
"""
    for attempt in (1, 2):
        answer = generate_response(prompt)
        try:
            data = json.loads(answer[answer.find("{"):answer.rfind("}") + 1])
            return data["slides"][:count]
        except (ValueError, KeyError):
            if attempt == 2:
                raise


def choose_image(subject, candidates):
    """Let Gemini look at the pictures. Return a suitable one, or None."""
    contents = [f"""
These pictures are candidates for a classroom slide about: {subject}

Reply with ONLY the number of one picture that clearly and directly
illustrates this subject. Reply 0 if none does.

Reject a picture if:
- it has any text or labels in a language other than English
- it matches only a word, such as hand tools for software tools
- it is unrelated, unclear, or you are not sure
"""]
    for number, (url, data, _) in enumerate(candidates, start=1):
        mime = "image/png" if ".png" in url.lower() else "image/jpeg"
        contents += [f"Picture {number}:",
                     types.Part.from_bytes(data=data, mime_type=mime)]

    try:
        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
        answer = client.models.generate_content(
            model=st.secrets.get("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=contents,
        ).text
        number = int(re.search(r"\d+", answer).group())
    except Exception:
        return None  # no picture is better than a wrong one

    return candidates[number - 1] if 1 <= number <= len(candidates) else None


def find_image(query, subject, used):
    """Return (image bytes, credit) from Wikimedia Commons, or None."""
    candidates = []
    try:
        reply = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query", "format": "json", "generator": "search",
                "gsrsearch": f"{query} filetype:bitmap|drawing",
                "gsrnamespace": 6, "gsrlimit": 8, "prop": "imageinfo",
                "iiprop": "url|extmetadata", "iiurlwidth": 960,
            },
            headers=HEADERS, timeout=15,
        )
        pages = reply.json().get("query", {}).get("pages", {}).values()

        for page in sorted(pages, key=lambda p: p.get("index", 99)):
            info = page["imageinfo"][0]
            url = info.get("thumburl", "")
            path = urlsplit(url).path.lower()
            if url in used or not path.endswith((".png", ".jpg", ".jpeg")):
                continue
            picture = requests.get(url, headers=HEADERS, timeout=15)
            if picture.status_code != 200:
                continue
            meta = info.get("extmetadata", {})
            author = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", ""))
            author = " ".join(html.unescape(author).split())[:60] or "Unknown author"
            licence = meta.get("LicenseShortName", {}).get("value", "see source")
            candidates.append(
                (url, picture.content,
                 (f"{author}, {licence}", info["descriptionurl"]))
            )
            if len(candidates) == 4:
                break
    except (requests.RequestException, ValueError, KeyError, IndexError):
        pass

    chosen = choose_image(subject, candidates) if candidates else None
    if not chosen:
        return None
    used.add(chosen[0])
    return chosen[1], chosen[2]


def add_text(slide, left, top, width, height, lines, size, colour, bold=False):
    frame = slide.shapes.add_textbox(left, top, width, height).text_frame
    frame.word_wrap = True
    for number, line in enumerate(lines):
        para = frame.paragraphs[0] if number == 0 else frame.add_paragraph()
        para.text = line
        para.space_after = Pt(10)
        para.font.size = Pt(size)
        para.font.bold = bold
        para.font.color.rgb = colour
    return frame


def add_box(slide, left, top, width, height, colour, shape=MSO_SHAPE.RECTANGLE):
    box = slide.shapes.add_shape(shape, left, top, width, height)
    box.fill.solid()
    box.fill.fore_color.rgb = colour
    box.line.fill.background()
    return box


def add_picture(slide, image, max_height):
    data, (credit, source) = image
    picture = slide.shapes.add_picture(io.BytesIO(data), 0, 0)
    scale = min(Inches(4.8) / picture.width, max_height / picture.height)
    picture.width = int(picture.width * scale)
    picture.height = int(picture.height * scale)
    picture.left = Inches(8.2) + (Inches(4.8) - picture.width) // 2
    picture.top = Inches(1.55)
    frame = add_text(slide, Inches(8.2), picture.top + picture.height,
                     Inches(4.8), Inches(0.3),
                     [f"Image: {credit} (Wikimedia Commons)"], 9, DARK)
    frame.paragraphs[0].runs[0].hyperlink.address = source


def add_flow(slide, steps, top, height):
    """Draw a simple top-to-bottom diagram of the steps."""
    gap = Inches(0.18)
    box_height = min(Inches(0.75), (height - gap * (len(steps) - 1)) // len(steps))
    colours = [PURPLE, PINK]

    for index, step in enumerate(steps):
        y = top + index * (box_height + gap)
        box = add_box(slide, Inches(8.6), y, Inches(4), box_height,
                      colours[index % 2], MSO_SHAPE.ROUNDED_RECTANGLE)
        box.text_frame.word_wrap = True
        box.text_frame.margin_top = box.text_frame.margin_bottom = 0
        box.text_frame.text = step
        box.text_frame.paragraphs[0].font.size = Pt(14)
        box.text_frame.paragraphs[0].font.color.rgb = WHITE

        if index < len(steps) - 1:
            add_box(slide, Inches(10.45), y + box_height, Inches(0.3), gap,
                    DARK, MSO_SHAPE.DOWN_ARROW)


def add_table(slide, rows):
    columns = min(3, max(len(row) for row in rows))
    table = slide.shapes.add_table(
        len(rows), columns, Inches(0.5), Inches(3.6),
        Inches(12.3), Inches(0.5 * len(rows))
    ).table

    for r, row in enumerate(rows):
        for c in range(columns):
            cell = table.cell(r, c)
            cell.text = str(row[c]) if c < len(row) else ""
            cell.text_frame.paragraphs[0].font.size = Pt(16)


def gradient(shape, first, second, angle=30):
    shape.fill.gradient()
    shape.fill.gradient_angle = angle
    shape.fill.gradient_stops[0].color.rgb = first
    shape.fill.gradient_stops[1].color.rgb = second


def add_cover(deck, layout, topic, subtitle, image):
    cover = deck.slides.add_slide(layout)
    gradient(add_box(cover, 0, 0, deck.slide_width, deck.slide_height, PURPLE),
             RGBColor(49, 46, 129), PINK)

    # decorative circles
    for left, top, size, colour in (
        (10.9, -1.2, 3.6, RGBColor(147, 51, 234)),
        (-1.0, 5.9, 2.8, RGBColor(219, 39, 119)),
        (7.3, 6.6, 1.6, AMBER),
    ):
        add_box(cover, Inches(left), Inches(top), Inches(size), Inches(size),
                colour, MSO_SHAPE.OVAL)

    width = Inches(6.8) if image else Inches(11.3)
    badge = add_box(cover, Inches(0.8), Inches(0.9), Inches(3.3), Inches(0.55),
                    AMBER, MSO_SHAPE.ROUNDED_RECTANGLE)
    badge.text_frame.text = "NIELIT EduPilot AI"
    badge.text_frame.paragraphs[0].font.size = Pt(18)
    badge.text_frame.paragraphs[0].font.bold = True
    badge.text_frame.paragraphs[0].font.color.rgb = DARK

    size = 54 if len(topic) <= 30 else 40 if len(topic) <= 70 else 30
    add_text(cover, Inches(0.8), Inches(1.9), width, Inches(2.8),
             [topic], size, WHITE, True)
    add_box(cover, Inches(0.9), Inches(4.8), Inches(2.5), Inches(0.1), AMBER)
    add_text(cover, Inches(0.8), Inches(5.1), width, Inches(0.8),
             [subtitle], 24, WHITE)

    if image:
        data, (credit, source) = image
        add_box(cover, Inches(7.95), Inches(1.55), Inches(4.7), Inches(4.4),
                WHITE, MSO_SHAPE.ROUNDED_RECTANGLE)
        picture = cover.shapes.add_picture(io.BytesIO(data), 0, 0)
        scale = min(Inches(4.3) / picture.width, Inches(4.0) / picture.height)
        picture.width = int(picture.width * scale)
        picture.height = int(picture.height * scale)
        picture.left = Inches(10.3) - picture.width // 2
        picture.top = Inches(3.75) - picture.height // 2
        frame = add_text(cover, Inches(7.95), Inches(6.0), Inches(4.7), Inches(0.4),
                         [f"Image: {credit} (Wikimedia Commons)"], 9, WHITE)
        frame.paragraphs[0].runs[0].hyperlink.address = source


def add_agenda(deck, layout, titles):
    slide = deck.slides.add_slide(layout)
    add_box(slide, 0, 0, deck.slide_width, Inches(1.2), PURPLE)
    add_box(slide, 0, Inches(1.2), deck.slide_width, Inches(0.08), PINK)
    add_text(slide, Inches(0.5), Inches(0.22), Inches(12), Inches(0.9),
             ["What we will learn"], 30, WHITE, True)
    half = (len(titles) + 1) // 2

    for column, part in enumerate((titles[:half], titles[half:])):
        lines = [f"{column * half + i + 1}.  {t}" for i, t in enumerate(part)]
        if lines:
            add_text(slide, Inches(0.6 + column * 6.3), Inches(1.6),
                     Inches(5.9), Inches(5.6), lines, 16, DARK)


def build_pptx(topic, subtitle, slides):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    blank = deck.slide_layouts[6]
    used = set()

    first_query = slides[0].get("image_query") if slides else topic
    cover_image = find_image(
        first_query or topic, f"{topic} ({subtitle} computer course)", used
    )
    add_cover(deck, blank, topic, subtitle, cover_image)
    add_agenda(deck, blank, [str(item.get("title", "")) for item in slides])

    for number, item in enumerate(slides, start=3):
        slide = deck.slides.add_slide(blank)
        add_box(slide, 0, 0, deck.slide_width, Inches(1.2), PURPLE)
        add_box(slide, 0, Inches(1.2), deck.slide_width, Inches(0.08), PINK)
        add_text(slide, Inches(0.5), Inches(0.22), Inches(12.3), Inches(0.9),
                 [str(item.get("title", ""))], 30, WHITE, True)
        add_text(slide, Inches(12.3), Inches(6.95), Inches(0.9), Inches(0.4),
                 [str(number)], 12, PURPLE)

        if item.get("notes"):
            slide.notes_slide.notes_text_frame.text = str(item["notes"])

        bullets = ["• " + str(b) for b in item.get("bullets", [])[:5]]
        table = item.get("table") or []
        flow = [str(step) for step in item.get("flow") or []][:5]
        code = str(item.get("code") or "").strip()

        if len(table) > 1:
            add_text(slide, Inches(0.5), Inches(1.5), Inches(12.3), Inches(2),
                     bullets[:3], 18, DARK)
            add_table(slide, table[:6])
            continue

        image = find_image(
            item.get("image_query") or str(item.get("title", "")),
            f"{item.get('title', '')} (lesson: {topic}, {subtitle} course)",
            used,
        )
        side = bool(image or flow)
        width = Inches(7.4) if side else Inches(12.3)
        lower = code or item.get("example")

        add_text(slide, Inches(0.5), Inches(1.5), width,
                 Inches(3.5 if lower else 5.3), bullets, 16 if side else 18, DARK)

        if lower:
            box = add_box(slide, Inches(0.5), Inches(5.15), width, Inches(1.95),
                          DARK if code else SOFT, MSO_SHAPE.ROUNDED_RECTANGLE)
            frame = box.text_frame
            frame.word_wrap = True
            frame.text = code if code else "Example: " + str(lower)
            for para in frame.paragraphs:
                para.alignment = PP_ALIGN.LEFT
                para.font.size = Pt(14 if code else 18)
                para.font.color.rgb = WHITE if code else PINK
                if code:
                    para.font.name = "Consolas"

        if image:
            add_picture(slide, image, Inches(4.6 if not flow else 2.7))
            if flow:
                add_flow(slide, flow, Inches(4.75), Inches(2.0))
        elif flow:
            add_flow(slide, flow, Inches(1.6), Inches(5.2))

    output = io.BytesIO()
    deck.save(output)
    return output.getvalue()
