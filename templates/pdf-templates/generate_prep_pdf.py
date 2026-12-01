#!/usr/bin/env python3
"""
generate_prep_pdf.py - Workshop Harness Dual PDF Generator
Uses ReportLab, PyMuPDF (fitz), and Pillow to render Markdown tables, fenced code blocks,
callouts, and lists into two publication-quality PDFs when run on a workshop project:
  1. Attendee Handout PDF (<name>-prep-guide.pdf) - Setup, Compatibility, ELI5, Labs, Prompt Pack, FAQ
  2. Facilitator & TA Field Packet PDF (<name>-facilitator-kit.pdf) - Runbook, Cheatsheet, TA Playbook, Venue, Signage, Comms, Audit
"""

import glob
import json
import os
import re
import sys
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


def _strip_em_dash(text: str) -> str:
    if "\u2014" not in text:
        return text
    text = re.sub(r"(?<=\S)\u2014(?=\S)", " - ", text)
    return text.replace("\u2014", "-")


def format_pdf_text(text: str, use_cjk_font: bool = False) -> str:
    """Sanitize em-dashes, escape XML, and apply bold/italic/inline-code/link formatting safely."""
    text = _strip_em_dash(text)

    # Extract inline code spans before XML escaping so inner markdown isn't double-processed
    code_tokens = []

    def _hold_code(m):
        idx = len(code_tokens)
        code_tokens.append(m.group(1))
        return f"@@CODE{idx}@@"

    text = re.sub(r"`([^`\n]+)`", _hold_code, text)

    # Convert markdown links [label](url) -> **label** (url)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"**\1** (\2)", text)

    escaped = xml_escape(text)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", escaped)

    for idx, code_val in enumerate(code_tokens):
        code_esc = xml_escape(_strip_em_dash(code_val))
        has_cjk = bool(re.search(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7a3]", code_val))
        if use_cjk_font and has_cjk:
            replacement = f'<font color="#1e40af"><b>{code_esc}</b></font>'
        else:
            replacement = f'<font name="Courier" color="#1e40af">{code_esc}</font>'
        escaped = escaped.replace(f"@@CODE{idx}@@", replacement)

    return escaped


def _select_pdf_font(md_files) -> str:
    """Detect Korean, Japanese, or Chinese content in docs and register a built-in ReportLab CID font."""
    from reportlab.lib.fonts import addMapping
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont

    sample = ""
    for fp in md_files[:15]:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                sample += f.read(4096)
        except Exception:
            continue

    cid_font = None
    if re.search(r"[\uac00-\ud7a3]", sample):
        cid_font = "HYGothic-Medium"
    elif re.search(r"[\u3040-\u30ff]", sample):
        cid_font = "HeiseiKakuGo-W5"
    elif re.search(r"[\u4e00-\u9fff]", sample):
        cid_font = "STSong-Light"

    if cid_font:
        pdfmetrics.registerFont(UnicodeCIDFont(cid_font))
        for bold_flag in (0, 1):
            for italic_flag in (0, 1):
                addMapping(cid_font, bold_flag, italic_flag, cid_font)
        return cid_font
    return "Helvetica"


def _is_table_sep(line: str) -> bool:
    stripped = line.strip()
    return bool(re.match(r"^\|?[\s:|\-]+\|[\s:|\-]*$", stripped)) and "-" in stripped


def _split_table_row(line: str) -> list:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [cell.strip() for cell in s.split("|")]


def _render_markdown_into_story(md_text: str, story: list, styles_map: dict, use_cjk_font: bool):
    """Parse Markdown blocks (headings, tables, fenced code, blockquotes, lists, HRs) into ReportLab flowables."""
    from reportlab.lib import colors
    from reportlab.platypus import HRFlowable, Paragraph, Preformatted, Spacer, Table, TableStyle

    lines = md_text.splitlines()
    n = len(lines)
    i = 0

    while i < n:
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block ```
        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith("```"):
                wrapped = textwrap.wrap(_strip_em_dash(lines[i]), width=84, replace_whitespace=False, drop_whitespace=False)
                if not wrapped:
                    code_lines.append("")
                else:
                    code_lines.extend(wrapped)
                i += 1
            if i < n and lines[i].strip().startswith("```"):
                i += 1
            code_block_text = "\n".join(code_lines) or " "
            has_cjk = bool(re.search(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7a3]", code_block_text))
            code_style = styles_map["code_cjk"] if (use_cjk_font and has_cjk) else styles_map["code"]
            pre = Preformatted(code_block_text, code_style)
            tbl = Table([[pre]], colWidths=[515])
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cbd5e1")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 6))
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cbd5e1"), spaceBefore=4, spaceAfter=6))
            i += 1
            continue

        # Markdown pipe table
        if "|" in stripped and i + 1 < n and _is_table_sep(lines[i + 1]):
            header_cells = _split_table_row(stripped)
            i += 2  # skip header + separator
            data_rows = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                data_rows.append(_split_table_row(lines[i]))
                i += 1

            num_cols = max(1, len(header_cells))
            col_width = 515.0 / num_cols
            table_data = []
            header_row = [
                Paragraph(format_pdf_text(c, use_cjk_font), styles_map["th"])
                for c in (header_cells + [""] * num_cols)[:num_cols]
            ]
            table_data.append(header_row)
            for dr in data_rows:
                padded = (dr + [""] * num_cols)[:num_cols]
                table_data.append([Paragraph(format_pdf_text(c, use_cjk_font), styles_map["td"]) for c in padded])

            tbl = Table(table_data, colWidths=[col_width] * num_cols, repeatRows=1)
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 8))
            continue

        # Blockquote > ...
        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            q_text = format_pdf_text(" ".join(quote_lines), use_cjk_font)
            tbl = Table([[Paragraph(q_text, styles_map["callout"])]], colWidths=[515])
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")),
                ("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor("#1a73e8")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 6))
            continue

        # Headings
        if stripped.startswith("# "):
            story.append(Paragraph(format_pdf_text(stripped[2:].strip(), use_cjk_font), styles_map["h1"]))
            i += 1
            continue
        if stripped.startswith("## "):
            story.append(Paragraph(format_pdf_text(stripped[3:].strip(), use_cjk_font), styles_map["h2"]))
            i += 1
            continue
        if stripped.startswith("### "):
            story.append(Paragraph(format_pdf_text(stripped[4:].strip(), use_cjk_font), styles_map["h3"]))
            i += 1
            continue

        # Bullet or checkbox list
        if stripped.startswith("- [ ] ") or stripped.startswith("- [x] ") or stripped.startswith("- [X] "):
            checked = stripped[3] in ("x", "X")
            box = "[x]" if checked else "[ ]"
            story.append(Paragraph(f"{box} {format_pdf_text(stripped[6:].strip(), use_cjk_font)}", styles_map["bullet"]))
            i += 1
            continue
        if stripped.startswith("- ") or stripped.startswith("* "):
            story.append(Paragraph(f"- {format_pdf_text(stripped[2:].strip(), use_cjk_font)}", styles_map["bullet"]))
            i += 1
            continue

        # Numbered list
        m_num = re.match(r"^(\d+\.)\s+(.+)$", stripped)
        if m_num:
            story.append(Paragraph(f"<b>{m_num.group(1)}</b> {format_pdf_text(m_num.group(2), use_cjk_font)}", styles_map["bullet"]))
            i += 1
            continue

        # Regular paragraph
        story.append(Paragraph(format_pdf_text(stripped, use_cjk_font), styles_map["body"]))
        i += 1


def _build_styles(base_font: str) -> dict:
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "DocTitle", parent=styles["Heading1"], fontName=base_font, fontSize=22, leading=28,
            textColor=colors.HexColor("#1a73e8"), spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "CustomH1", parent=styles["Heading1"], fontName=base_font, fontSize=16, leading=21,
            textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "CustomH2", parent=styles["Heading2"], fontName=base_font, fontSize=13, leading=17,
            textColor=colors.HexColor("#1e293b"), spaceBefore=8, spaceAfter=5,
        ),
        "h3": ParagraphStyle(
            "CustomH3", parent=styles["Heading3"], fontName=base_font, fontSize=11, leading=15,
            textColor=colors.HexColor("#334155"), spaceBefore=6, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "CustomBody", parent=styles["BodyText"], fontName=base_font, fontSize=9.5, leading=14,
            textColor=colors.HexColor("#334155"), spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "CustomBullet", parent=styles["BodyText"], fontName=base_font, fontSize=9.5, leading=14,
            textColor=colors.HexColor("#334155"), leftIndent=12, spaceAfter=4,
        ),
        "callout": ParagraphStyle(
            "CustomCallout", parent=styles["BodyText"], fontName=base_font, fontSize=9.5, leading=14,
            textColor=colors.HexColor("#1e3a8a"), spaceAfter=2,
        ),
        "th": ParagraphStyle(
            "TableHeader", parent=styles["BodyText"], fontName=base_font, fontSize=8.5, leading=12,
            textColor=colors.white,
        ),
        "td": ParagraphStyle(
            "TableCell", parent=styles["BodyText"], fontName=base_font, fontSize=8.5, leading=12,
            textColor=colors.HexColor("#1e293b"),
        ),
        "code": ParagraphStyle(
            "CodeBlock", fontName="Courier", fontSize=8, leading=11, textColor=colors.HexColor("#0f172a"),
        ),
        "code_cjk": ParagraphStyle(
            "CodeBlockCjk", fontName=base_font, fontSize=8, leading=11, textColor=colors.HexColor("#0f172a"),
        ),
    }


def _render_single_pdf(
    doc_files: list,
    output_pdf_path: str,
    cover_title: str,
    cover_subtitle: str,
    meta_rows: list,
    base_font: str,
    use_cjk_font: bool,
):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    os.makedirs(os.path.dirname(os.path.abspath(output_pdf_path)), exist_ok=True)
    styles_map = _build_styles(base_font)

    def _draw_footer(canvas_obj, doc_obj):
        canvas_obj.saveState()
        canvas_obj.setFont(base_font, 8)
        canvas_obj.setFillColor(colors.HexColor("#64748b"))
        canvas_obj.drawString(36, 20, _strip_em_dash(cover_title)[:70])
        canvas_obj.drawRightString(A4[0] - 36, 20, f"Page {doc_obj.page}")
        canvas_obj.restoreState()

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=38,
    )

    story = [
        Paragraph(format_pdf_text(cover_title, use_cjk_font), styles_map["title"]),
        HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1a73e8"), spaceAfter=12),
        Paragraph(format_pdf_text(cover_subtitle, use_cjk_font), styles_map["body"]),
        Spacer(1, 10),
    ]

    if meta_rows:
        tbl_rows = [
            [
                Paragraph(format_pdf_text(k, use_cjk_font), styles_map["th"]),
                Paragraph(format_pdf_text(v, use_cjk_font), styles_map["td"]),
            ]
            for k, v in meta_rows
        ]
        meta_tbl = Table(tbl_rows, colWidths=[140, 375])
        meta_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#1e293b")),
            ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#f8fafc")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(meta_tbl)
        story.append(Spacer(1, 16))

    story.append(PageBreak())

    for filepath in doc_files:
        fp = Path(filepath)
        rel_label = fp.name
        story.append(Paragraph(format_pdf_text(f"Section: {rel_label}", use_cjk_font), styles_map["h3"]))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceAfter=8))
        content = fp.read_text(encoding="utf-8", errors="ignore")
        _render_markdown_into_story(content, story, styles_map, use_cjk_font)
        story.append(Spacer(1, 12))
        story.append(PageBreak())

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)


def generate_pdf(docs_dir: str, output_pdf_path: str, preview_dir: str):
    try:
        import reportlab  # noqa: F401
    except ImportError as exc:
        print(f"Error: reportlab is not installed ({exc}). Run: pip install reportlab pymupdf pillow")
        sys.exit(1)

    docs_path = Path(docs_dir).resolve()
    workshop_root = docs_path.parent
    manifest_path = workshop_root / "workshop.json"
    os.makedirs(os.path.dirname(os.path.abspath(output_pdf_path)), exist_ok=True)
    os.makedirs(preview_dir, exist_ok=True)

    # Collect manifest metadata if running inside a scaffolded workshop
    manifest = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}

    is_workshop = bool(manifest) or (workshop_root / "RUNBOOK.md").exists() or (workshop_root / "workshop" / "03_labs").exists()
    lang = (manifest.get("lang") or "").lower()

    if is_workshop:
        attendee_candidates = [
            workshop_root / "SETUP_GUIDE.md",
            docs_path / "00-architecture-compatibility-matrix.md",
            docs_path / "01-hardware-and-env.md",
            docs_path / "18-intel-mac-prep.md",
            docs_path / "eli5-concept-cheat-sheet.md",
            workshop_root / "workshop" / "03_labs" / "README.md",
        ]
        labs_dir = workshop_root / "workshop" / "03_labs"
        if labs_dir.exists():
            attendee_candidates.extend(sorted(labs_dir.glob("[0-9][0-9]_lab_*.md")))
        attendee_candidates.extend([
            workshop_root / "prompt-pack" / "README.md",
            docs_path / "20-faq.md",
        ])
        attendee_files = [str(p) for p in attendee_candidates if p.exists()]

        facilitator_candidates = [
            workshop_root / "RUNBOOK.md",
            docs_path / "facilitator" / "SPEAKER_CHEATSHEET.md",
            docs_path / "facilitator" / "TA_PLAYBOOK.md",
            docs_path / "facilitator" / "VENUE_CHECKLIST.md",
            docs_path / "facilitator" / "ROOM_SIGNAGE.md",
            docs_path / "facilitator" / "EVENT_COMMS.md",
            docs_path / "00-persona-loop-review-report.md",
        ]
        facilitator_files = [str(p) for p in facilitator_candidates if p.exists()]
    else:
        attendee_files = sorted(glob.glob(os.path.join(docs_dir, "*.md")))
        if not attendee_files:
            attendee_files = sorted(glob.glob("*.md"))
        facilitator_files = []

    all_sample_files = attendee_files + facilitator_files
    base_font = _select_pdf_font(all_sample_files)
    use_cjk = base_font != "Helvetica"
    is_ko = lang == "ko" or base_font == "HYGothic-Medium"

    ws_name = manifest.get("name") or workshop_root.name
    ws_topic = manifest.get("topic") or "Hands-on Technical Workshop"
    ws_duration = manifest.get("duration_minutes") or 60
    ws_stack = ", ".join(manifest.get("stack") or [])
    ws_model = (manifest.get("models") or {}).get("cloud") or ""
    ev = manifest.get("event") or {}
    ws_event = ev.get("event_name") or "Hands-on AI Workshop"
    ws_fac = ev.get("facilitator") or ("리드 진행자" if is_ko else "Workshop Lead Facilitator")
    ws_repo = ev.get("repo") or f"YOUR_ORG/{ws_name}"

    if is_ko:
        att_title = f"{ws_topic} - 참가자 핸즈온 핸드아웃"
        att_sub = "사전 환경 세팅, OS 호환성 폴백, 핵심 개념 치트시트, 단계별 실습 가이드 및 FAQ를 담은 참가자용 문서입니다."
        meta_rows = [
            ("행사명", ws_event),
            ("진행자", ws_fac),
            ("세션 시간", f"{ws_duration}분"),
            ("기술 스택", ws_stack or "python"),
            ("기본 모델", ws_model or "-"),
            ("레포지토리", f"https://github.com/{ws_repo}"),
        ]
    else:
        att_title = f"{ws_topic} - Attendee Handout"
        att_sub = "Complete attendee packet covering environment setup, architecture fallbacks, ELI5 cheat sheet, step-by-step labs, and FAQ."
        meta_rows = [
            ("Event", ws_event),
            ("Facilitator", ws_fac),
            ("Duration", f"{ws_duration} Minutes"),
            ("Tech Stack", ws_stack or "python"),
            ("Primary Model", ws_model or "-"),
            ("Repository", f"https://github.com/{ws_repo}"),
        ]

    print(f"📄 Building Attendee PDF ({len(attendee_files)} docs) -> '{output_pdf_path}'...")
    _render_single_pdf(attendee_files, output_pdf_path, att_title, att_sub, meta_rows, base_font, use_cjk)
    print(f"✅ Attendee PDF Build Successful: {output_pdf_path}")

    if facilitator_files:
        out_p = Path(output_pdf_path)
        fac_pdf_name = out_p.name.replace("-prep-guide.pdf", "-facilitator-kit.pdf")
        if fac_pdf_name == out_p.name:
            fac_pdf_name = f"{out_p.stem}-facilitator-kit.pdf"
        fac_pdf_path = str(out_p.with_name(fac_pdf_name))
        if is_ko:
            fac_title = f"{ws_topic} - 진행자 및 TA 현장 운영 패킷"
            fac_sub = "세션 런북, 라이브 코딩 치트시트, TA 에러 대응 카드, 행사장 점검표, 현장 보드, 행사 공지 및 사전 점검 리포트입니다."
        else:
            fac_title = f"{ws_topic} - Facilitator & TA Field Packet"
            fac_sub = "Complete facilitator & TA operations packet: Runbook, Speaker Cheatsheet, TA Playbook, Venue Checklist, Room Signage, Event Comms, and Persona Audit."
        print(f"📄 Building Facilitator Kit PDF ({len(facilitator_files)} docs) -> '{fac_pdf_path}'...")
        _render_single_pdf(facilitator_files, fac_pdf_path, fac_title, fac_sub, meta_rows, base_font, use_cjk)
        print(f"✅ Facilitator Kit PDF Build Successful: {fac_pdf_path}")

    # Generate preview image if pymupdf & pillow installed
    try:
        import fitz  # PyMuPDF
        from PIL import Image

        pdf_doc = fitz.open(output_pdf_path)
        print(f"🖼️ Rendering {len(pdf_doc)} pages preview contact sheet...")

        images = []
        for page_index in range(min(len(pdf_doc), 8)):
            page = pdf_doc.load_page(page_index)
            pix = page.get_pixmap(dpi=150)
            img_path = os.path.join(preview_dir, f"page_{page_index+1}.png")
            pix.save(img_path)
            images.append(Image.open(img_path))

        if images:
            w, h = images[0].size
            cols = 4
            rows = (len(images) + cols - 1) // cols
            contact = Image.new("RGB", (w * cols, h * rows), (240, 240, 240))
            for idx, img in enumerate(images):
                r = idx // cols
                c = idx % cols
                contact.paste(img, (c * w, r * h))
            contact_path = os.path.join(preview_dir, "contact_sheet.png")
            contact.save(contact_path)
            print(f"🖼️ Contact sheet preview created: {contact_path}")
    except Exception as e:
        print(f"ℹ️ Preview generation skipped ({e})")


if __name__ == "__main__":
    docs_path = sys.argv[1] if len(sys.argv) > 1 else "docs"
    out_pdf = sys.argv[2] if len(sys.argv) > 2 else "output/pdf/prep-guide.pdf"
    preview = sys.argv[3] if len(sys.argv) > 3 else "tmp/pdfs"
    generate_pdf(docs_path, out_pdf, preview)
