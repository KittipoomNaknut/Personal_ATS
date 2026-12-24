"""Regular expressions and word lists behind :mod:`ats_core.privacy.pii`."""

from __future__ import annotations

import re
from typing import Final

# ── Shared pattern pieces ────────────────────────────────────────────────

THAI_LETTERS: Final = r"ก-๎"
SEGMENT_SPLIT: Final = re.compile(r"\s*[|\u2022\u00b7]\s*|\t+| {3,}")
SEGMENT_LEAD: Final = re.compile(r"[\s\-\u2022*\d.)]*")  # bullets / numbering
EN_END: Final = r"(?![A-Za-z])"
OPTIONAL_SEPARATOR_VALUE: Final = r"\s*(?:[:\uff1a=]|-(?=\s))?\s*(?P<value>\S.*)"
COLON_VALUE: Final = r"\s*[:\uff1a]\s*(?P<value>\S.*)"


def _label(alternatives: str, value: str) -> re.Pattern[str]:
    return re.compile(f"(?:{alternatives}){value}", re.IGNORECASE)


# ── Labelled fields (label must start the segment) ───────────────────────

NAME_LABEL: Final = _label(
    rf"ชื่อ\s*[-\u2013]?\s*(?:นาม)?สกุล|ชื่อและนามสกุล|ชื่อจริง|ชื่อ|(?:full\s+)?name{EN_END}",
    COLON_VALUE,
)
DOB_LABEL: Final = _label(
    r"วัน\s*/?\s*เดือน\s*/?\s*ปี\s*เกิด|วันเดือนปีเกิด|วันเกิด|เกิดวันที่"
    rf"|(?:date\s+of\s+birth|birth\s*date|birthday|d\.?\s?o\.?\s?b\.?|born){EN_END}",
    OPTIONAL_SEPARATOR_VALUE,
)
RELIGION_LABEL: Final = _label(rf"ศาสนา|religion{EN_END}", OPTIONAL_SEPARATOR_VALUE)
MARITAL_LABEL: Final = _label(
    rf"สถานภาพ(?:สมรส|การสมรส)?|สถานะ(?:การ)?สมรส|marital\s+status{EN_END}",
    OPTIONAL_SEPARATOR_VALUE,
)
ADDRESS_LABEL: Final = _label(
    rf"ที่อยู่(?:ปัจจุบัน|ตามทะเบียนบ้าน|ที่ติดต่อได้)?|(?:home\s+|current\s+)?address{EN_END}",
    OPTIONAL_SEPARATOR_VALUE,
)
# A bare "line" needs a colon ("Product line management" is not an ID);
# an explicit "Line ID" does not.
MESSAGING_LABEL: Final = _label(
    r"line|ไลน์|skype|wechat|telegram|whatsapp", rf"(?:\s*id)?{COLON_VALUE}"
)
MESSAGING_ID_LABEL: Final = _label(
    r"(?:line|skype|wechat|telegram|whatsapp)\s*id|ไอดีไลน์", OPTIONAL_SEPARATOR_VALUE
)

# ── Free-standing identifiers ────────────────────────────────────────────

THAI_ID: Final = re.compile(r"(?<!\d)\d(?:[\s-]?\d){12}(?!\d)")
THAI_ID_LABEL: Final = re.compile(
    r"เลข(?:ที่)?บัตร(?:ประจำตัว)?ประชาชน|เลขประจำตัวประชาชน|บัตรประชาชน"
    r"|national\s*id|citizen\s*id|id\s*card|id\s*no\.?",
    re.IGNORECASE,
)
PROFILE_URL: Final = re.compile(
    r"(?:https?://)?(?:(?:www|m|mobile|th)\.)?"
    r"(?:linkedin\.com/(?:in|pub)/|github\.com/|gitlab\.com/|bitbucket\.org/"
    r"|facebook\.com/|fb\.com/|instagram\.com/|twitter\.com/|x\.com/|tiktok\.com/@"
    r"|medium\.com/@|behance\.net/|dribbble\.com/|t\.me/|line\.me/ti/p/)"
    r"[^\s|,;)\]>]+",
    re.IGNORECASE,
)

# "somchai [at] example [dot] com" and similar spam-avoiding spellings.
OBFUSCATED_EMAIL: Final = re.compile(
    r"[A-Za-z0-9._%+-]+\s*[\[(]?\s*(?:at|@)\s*[\])]?\s*[A-Za-z0-9-]+"
    r"(?:\s*[\[(]?\s*(?:dot|\.)\s*[\])]?\s*[A-Za-z]{2,})+",
    re.IGNORECASE,
)

# ── Addresses ────────────────────────────────────────────────────────────

STREET_MARKERS: Final = re.compile(
    r"บ้านเลขที่|เลขที่|หมู่(?:ที่|บ้าน)?|ม\.\s?\d|ซอย|ซ\.|ถนน|ถ\.|ตรอก"
    rf"|(?<![A-Za-z])(?:road|rd\.|street|st\.|soi|moo|lane|avenue|ave\.){EN_END}"
    # House numbers such as 123/45, but not dates such as 06/2020 or 15/06/2538.
    r"|(?<![\d/])\d{1,4}/\d{1,3}(?![\d/])",
    re.IGNORECASE,
)
AREA_MARKERS: Final = re.compile(
    r"แขวง|ตำบล|ต\.|เขต|อำเภอ|อ\.|จังหวัด|จ\.|กรุงเทพ"
    rf"|(?<![A-Za-z])(?:sub-?district|district|province|tambon|amphoe|bangkok){EN_END}",
    re.IGNORECASE,
)
POSTAL_CODE: Final = re.compile(r"(?<!\d)[1-9]\d{4}(?!\d)")

# ── Names ────────────────────────────────────────────────────────────────

THAI_HONORIFIC: Final = r"(?:นางสาว|นาง|นาย|น\.ส\.|ดร\.|ว่าที่\s?ร\.ต\.)"
EN_HONORIFICS: Final = r"(?:Mr|Mrs|Ms|Miss|Dr)"
THAI_NAME_WORD: Final = rf"[{THAI_LETTERS}]{{2,}}"
EN_NAME_WORD: Final = r"[A-Z][a-zA-Z'\-]+"
ANY_NAME_WORD: Final = rf"(?:{THAI_NAME_WORD}|{EN_NAME_WORD})"
# Thai honorifics attach to the name ("นายสมชาย"), so they only count at the start
# of a segment (optionally after a "ชื่อ:" label) and must be followed by a first
# name and surname. Common words that merely start with an honorific (นายจ้าง
# "employer", นางพยาบาล "nurse") are excluded explicitly.
HONORIFIC_COMPOUNDS: Final = (
    "จ้าง|หน้า|ทุน|ช่าง|ตรวจ|ประกัน|สถานี|ท่า|อำเภอ|ร้อย|พัน|พล|ทหาร|ตำรวจ|ด่าน|ห้าง"
    "|กรัฐมนตรี|กเทศมนตรี|กสมาคม|กองค์การ|แบบ|พยาบาล|งาม|ฟ้า|เอก|กำนัล|สนม"
)
THAI_NAME_PART: Final = rf"[{THAI_LETTERS}]{{2,20}}"
THAI_HONORIFIC_NAME: Final = re.compile(
    r"^[\s\-\u2022*\d.)]*(?:ชื่อ(?:\s*[-\u2013]?\s*(?:นาม)?สกุล)?\s*[:\uff1a]?\s*)?"
    rf"{THAI_HONORIFIC}\s?(?!(?:{HONORIFIC_COMPOUNDS}))"
    rf"(?P<name>{THAI_NAME_PART}\s{THAI_NAME_PART})(?![{THAI_LETTERS}])"
)
# English titles need a period or a full name, so "Ms Excel" is not a person.
EN_HONORIFIC_NAME: Final = re.compile(
    rf"(?<![A-Za-z])(?:{EN_HONORIFICS}\.\s*(?P<name>{EN_NAME_WORD}(?:\s{EN_NAME_WORD}){{0,2}})"
    rf"|{EN_HONORIFICS}\s+(?P<name2>{EN_NAME_WORD}(?:\s{EN_NAME_WORD}){{1,2}}))"
)
HEADER_NAME_LINE: Final = re.compile(
    rf"^(?:{THAI_HONORIFIC}\s?(?!(?:{HONORIFIC_COMPOUNDS}))|{EN_HONORIFICS}\.?\s+)?"
    rf"(?P<name>{ANY_NAME_WORD}(?:\s{ANY_NAME_WORD}){{1,3}})$"
)
MAX_HEADER_NAME_LENGTH: Final = 50
HEADER_SEARCH_LINES: Final = 3
MIN_THAI_NAME_WORD: Final = 3
MIN_EN_NAME_WORD: Final = 2
# Words that make a short line a title rather than a person's name. Name words
# in these lists are also never redacted on their own. Thai compounds words
# without spaces ("วิศวกรซอฟต์แวร์"), so Thai entries match inside a word.
NOT_NAME_WORDS: Final = frozenset(
    {
        "resume", "curriculum", "vitae", "cv", "profile", "portfolio", "summary",
        "software", "senior", "junior", "lead", "principal", "staff", "chief", "head",
        "engineer", "developer", "programmer", "architect", "analyst", "scientist",
        "designer", "manager", "director", "consultant", "specialist", "officer",
        "intern", "assistant", "associate", "executive", "administrator", "coordinator",
        "data", "web", "backend", "frontend", "full", "stack", "devops", "cloud",
        "marketing", "sales", "product", "project", "business", "finance", "hr",
        "nurse", "teacher", "accountant", "technician",
    }
)  # fmt: skip
NOT_NAME_THAI_PARTS: Final = (
    "ประวัติ", "เรซูเม่", "วิศวกร", "นักพัฒนา", "นักวิเคราะห์", "นักออกแบบ", "นักบัญชี",
    "นักการตลาด", "ผู้จัดการ", "ผู้ช่วย", "ผู้อำนวยการ", "เจ้าหน้าที่", "พนักงาน", "พยาบาล",
    "ช่าง", "ครู", "อาจารย์", "แพทย์", "เภสัช", "ซอฟต์แวร์", "อาวุโส", "บริษัท", "โรงพยาบาล",
)  # fmt: skip

YEAR_IN_VALUE: Final = re.compile(r"(?<!\d)(?:19|20|24|25)\d{2}(?!\d)")
BUDDHIST_ERA_OFFSET: Final = 543
