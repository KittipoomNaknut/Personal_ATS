"""Parseability issues and their bilingual (Thai / English) messages."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final, Literal

__all__ = ["MESSAGES", "Issue", "IssueCode", "Language", "Severity", "render_issue"]

Language = Literal["th", "en"]


class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class IssueCode(StrEnum):
    EMPTY_DOCUMENT = "empty_document"
    NO_TEXT_LAYER = "no_text_layer"
    GARBLED_TEXT = "garbled_text"
    HIDDEN_TEXT = "hidden_text"
    CONTACT_IN_HEADER_FOOTER = "contact_in_header_footer"
    TEXT_IN_HEADER_FOOTER = "text_in_header_footer"
    TEXT_IN_TEXTBOX = "text_in_textbox"
    MULTI_COLUMN_LAYOUT = "multi_column_layout"
    TABLES_USED = "tables_used"
    TINY_FONT = "tiny_font"
    MISSING_CONTACT = "missing_contact"
    MISSING_SECTIONS = "missing_sections"
    BUDDHIST_ERA_YEARS = "buddhist_era_years"
    MIXED_ERA_YEARS = "mixed_era_years"
    IMAGES_PRESENT = "images_present"
    TOO_MANY_PAGES = "too_many_pages"


@dataclass(frozen=True, slots=True)
class Issue:
    code: IssueCode
    severity: Severity
    details: dict[str, str] = field(default_factory=dict)
    """Values interpolated into the message, e.g. affected pages."""


MESSAGES: Final[dict[IssueCode, dict[Language, tuple[str, str]]]] = {
    # code: {lang: (problem, how to fix)}
    IssueCode.EMPTY_DOCUMENT: {
        "en": (
            "Almost no text could be extracted.",
            "Export the resume as a text-based PDF or DOCX.",
        ),
        "th": ("ดึงข้อความออกมาได้น้อยมาก", "ส่งออก resume เป็น PDF ที่มีข้อความจริงหรือไฟล์ DOCX"),
    },
    IssueCode.NO_TEXT_LAYER: {
        "en": (
            "Page(s) {pages} look scanned: images without a text layer. ATSs cannot read them.",
            "Recreate the resume in Word/Google Docs and export to PDF instead of scanning.",
        ),
        "th": (
            "หน้า {pages} เป็นภาพสแกน ไม่มีชั้นข้อความ ATS อ่านไม่ได้",
            "สร้าง resume ใหม่ใน Word/Google Docs แล้วส่งออกเป็น PDF แทนการสแกน",
        ),
    },
    IssueCode.GARBLED_TEXT: {
        "en": (
            "Text is garbled after extraction ({reason}). An ATS will see the same broken text.",
            "Use standard Unicode fonts (for Thai e.g. TH Sarabun New, Noto Sans Thai) and "
            "re-export the PDF from Word/Google Docs.",
        ),
        "th": (
            "ข้อความเพี้ยนหลังดึงข้อความ ({reason}) ATS จะเห็นข้อความเพี้ยนแบบเดียวกัน",
            "ใช้ฟอนต์แบบ Unicode (ภาษาไทยเช่น TH Sarabun New, Noto Sans Thai) "
            "แล้วส่งออก PDF ใหม่จาก Word/Google Docs",
        ),
    },
    IssueCode.HIDDEN_TEXT: {
        "en": (
            "{chars} characters are invisible (white or tiny text). This looks like keyword "
            "stuffing and is penalised by ATSs and recruiters.",
            "Remove hidden text; list real skills visibly instead.",
        ),
        "th": (
            "มีตัวอักษรที่มองไม่เห็น {chars} ตัว (สีขาวหรือเล็กมาก) ดูเหมือนการยัด keyword "
            "ซึ่ง ATS และ recruiter มองเป็นข้อเสีย",
            "ลบข้อความที่ซ่อนไว้ และเขียน skill จริงให้มองเห็นชัดเจน",
        ),
    },
    IssueCode.CONTACT_IN_HEADER_FOOTER: {
        "en": (
            "Contact details are only in the page header/footer, which many ATSs ignore.",
            "Move name, e-mail and phone into the main body at the top of the page.",
        ),
        "th": (
            "ข้อมูลติดต่ออยู่ใน header/footer เท่านั้น ซึ่ง ATS หลายระบบไม่อ่าน",
            "ย้ายชื่อ อีเมล และเบอร์โทรมาไว้ในเนื้อหาหลักด้านบนของหน้า",
        ),
    },
    IssueCode.TEXT_IN_HEADER_FOOTER: {
        "en": (
            "{lines} line(s) of text are in the header/footer and may be skipped.",
            "Keep important content in the main body.",
        ),
        "th": (
            "มีข้อความ {lines} บรรทัดอยู่ใน header/footer และอาจถูกข้าม",
            "เก็บเนื้อหาสำคัญไว้ในเนื้อหาหลัก",
        ),
    },
    IssueCode.TEXT_IN_TEXTBOX: {
        "en": (
            "{lines} line(s) are inside text boxes, which many ATSs cannot read.",
            "Replace text boxes with normal paragraphs.",
        ),
        "th": (
            "มี {lines} บรรทัดอยู่ใน text box ซึ่ง ATS หลายระบบอ่านไม่ได้",
            "เปลี่ยน text box เป็นย่อหน้าปกติ",
        ),
    },
    IssueCode.MULTI_COLUMN_LAYOUT: {
        "en": (
            "Multi-column layout detected ({where}). ATSs read across columns and mix the content.",
            "Use a single-column layout.",
        ),
        "th": (
            "พบการจัดหน้าแบบหลายคอลัมน์ ({where}) ATS จะอ่านข้ามคอลัมน์ทำให้เนื้อหาปนกัน",
            "ใช้การจัดหน้าแบบคอลัมน์เดียว",
        ),
    },
    IssueCode.TABLES_USED: {
        "en": (
            "{count} table(s) found. Table cells are often read out of order.",
            "Use plain headings and bullet points instead of tables.",
        ),
        "th": (
            "พบตาราง {count} ตาราง ATS มักอ่านช่องในตารางผิดลำดับ",
            "ใช้หัวข้อและ bullet point แทนตาราง",
        ),
    },
    IssueCode.TINY_FONT: {
        "en": (
            "{share}% of the text is smaller than {size} pt.",
            "Use at least 10 pt for body text.",
        ),
        "th": (
            "ข้อความ {share}% มีขนาดเล็กกว่า {size} pt",
            "ใช้ขนาดตัวอักษรอย่างน้อย 10 pt สำหรับเนื้อหา",
        ),
    },
    IssueCode.MISSING_CONTACT: {
        "en": ("No {missing} found in the resume body.", "Add them at the top of the first page."),
        "th": ("ไม่พบ {missing} ในเนื้อหา resume", "ใส่ไว้ด้านบนของหน้าแรก"),
    },
    IssueCode.MISSING_SECTIONS: {
        "en": (
            "Standard section heading(s) not found: {sections}. "
            "ATSs rely on them to split the resume.",
            "Use standard headings such as Experience, Education, Skills.",
        ),
        "th": (
            "ไม่พบหัวข้อมาตรฐาน: {sections} ATS ใช้หัวข้อเหล่านี้แบ่งส่วนของ resume",
            "ใช้หัวข้อมาตรฐาน เช่น ประสบการณ์ทำงาน การศึกษา ทักษะ",
        ),
    },
    IssueCode.BUDDHIST_ERA_YEARS: {
        "en": (
            "Dates use Buddhist Era years (e.g. {example}). Many ATSs assume Gregorian years and "
            "miscalculate experience.",
            "Write years in Gregorian (A.D.), e.g. 2020 instead of 2563.",
        ),
        "th": (
            "วันที่ใช้ปี พ.ศ. (เช่น {example}) ATS หลายระบบเข้าใจว่าเป็น ค.ศ. ทำให้คำนวณประสบการณ์ผิด",
            "เขียนปีเป็น ค.ศ. เช่น 2020 แทน 2563",
        ),
    },
    IssueCode.MIXED_ERA_YEARS: {
        "en": (
            "Dates mix Buddhist Era and Gregorian years.",
            "Use one calendar consistently, preferably Gregorian.",
        ),
        "th": ("วันที่ใช้ปี พ.ศ. และ ค.ศ. ปนกัน", "ใช้ปีแบบเดียวทั้งฉบับ แนะนำ ค.ศ."),
    },
    IssueCode.IMAGES_PRESENT: {
        "en": (
            "{count} image(s) found. Any text inside images is invisible to ATSs.",
            "Make sure no important information exists only as an image.",
        ),
        "th": (
            "พบรูปภาพ {count} รูป ข้อความในรูปภาพ ATS อ่านไม่ได้",
            "ตรวจว่าไม่มีข้อมูลสำคัญที่อยู่ในรูปภาพเท่านั้น",
        ),
    },
    IssueCode.TOO_MANY_PAGES: {
        "en": ("The resume has {pages} pages.", "Aim for 1-2 pages."),
        "th": ("resume มี {pages} หน้า", "ควรมีความยาว 1-2 หน้า"),
    },
}


def render_issue(issue: Issue, language: Language = "th") -> tuple[str, str]:
    """Return ``(problem, fix)`` text for ``issue`` in ``language``."""
    problem, fix = MESSAGES[issue.code][language]
    return problem.format(**issue.details), fix.format(**issue.details)
