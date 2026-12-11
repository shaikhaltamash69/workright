"""Coordinate-aware word handling and fail-closed masking for MOHRE forms."""
from dataclasses import dataclass
from pathlib import Path
import re
from statistics import median
from typing import Any, List, Optional, Sequence, Tuple, Union


@dataclass(frozen=True)
class Word:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    page: int
    page_width: Optional[float] = None


@dataclass
class MaskResult:
    words: List[Word]
    safe_for_llm: bool
    warnings: List[str]
    identity_block_removed: bool = False
    words_removed_count: int = 0


def _word_list(text: str) -> List[str]:
    return re.findall(r"[\w]+|\([^)]*\)", text.casefold())


_ARABIC_SCRIPT = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]")


def restore_text_layer_token(token: str) -> str:
    """Restore logical Arabic order from character-pair RTL mojibake in PDF tokens."""
    def reverse_mojibake_pairs(match):
        run = match.group(0)
        pairs = [run[index:index + 2] for index in range(0, len(run), 2)]
        return "".join(reversed(pairs))

    repaired = re.sub(r"(?:(?:Ø|Ù)[^\s]){2,}", reverse_mojibake_pairs, token)
    repaired = re.sub(r"(?<=[A-Za-z\u0600-\u06ff])(?:\ufffd|ï¿½)(?=[A-Za-z\u0600-\u06ff])", "-", repaired)
    pieces = re.split(r"([^\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]+)", repaired)
    return "".join(piece[::-1] if _ARABIC_SCRIPT.search(piece) else piece for piece in pieces)


def _line_groups(words: Sequence[Word]) -> List[List[Word]]:
    if not words:
        return []
    heights = [max(0.0, word.y1 - word.y0) for word in words if word.y1 > word.y0]
    # Bilingual columns can have slightly different text baselines. A full
    # median word height aligns those rows while remaining below typical
    # line leading in the MOHRE form.
    tolerance = max(1.0, median(heights) if heights else 2.0)
    groups: List[List[Word]] = []
    for word in sorted(words, key=lambda item: (item.page, (item.y0 + item.y1) / 2, item.x0)):
        center = (word.y0 + word.y1) / 2
        matching = None
        for group in reversed(groups):
            if group[0].page != word.page:
                break
            group_center = median((item.y0 + item.y1) / 2 for item in group)
            if abs(center - group_center) <= tolerance:
                matching = group
                break
            if center - group_center > tolerance:
                break
        if matching is None:
            groups.append([word])
        else:
            matching.append(word)
    return groups


def rebuild_lines(words: Sequence[Word]) -> List[str]:
    """Rebuild lines, separating vertically overlapping text by baseline first."""
    lines = []
    for group in _line_groups(words):
        heights = [word.y1 - word.y0 for word in group if word.y1 > word.y0]
        split_tolerance = max(1.0, median(heights) * 0.45 if heights else 1.0)
        subgroups: List[List[Word]] = []
        for word in sorted(group, key=lambda item: ((item.y0 + item.y1) / 2, item.x0)):
            center = (word.y0 + word.y1) / 2
            matching = next((candidate for candidate in reversed(subgroups)
                             if abs(center - median((item.y0 + item.y1) / 2 for item in candidate)) <= split_tolerance), None)
            if matching is None:
                subgroups.append([word])
            else:
                matching.append(word)
        # x0 is the left edge used to restore the word order within each English line.
        lines.extend(
            " ".join(restore_text_layer_token(word.text) for word in sorted(line, key=lambda item: item.x0))
            for line in subgroups
        )
    return lines


def rebuild_bilingual_lines(words: Sequence[Word]) -> List[str]:
    """Align column rows in reading order, preserving English LTR and Arabic RTL."""
    page_widths = {}
    for word in words:
        if word.page_width:
            page_widths[word.page] = word.page_width
        else:
            page_widths[word.page] = max(page_widths.get(word.page, 0.0), word.x1)

    def center(group: Sequence[Word]) -> float:
        return median((word.y0 + word.y1) / 2 for word in group)

    def pair_rows(left_groups: Sequence[Sequence[Word]], right_groups: Sequence[Sequence[Word]]):
        """Monotonically align independently clustered columns with gap costs."""
        left_centers = [center(group) for group in left_groups]
        right_centers = [center(group) for group in right_groups]
        heights = [word.y1 - word.y0 for group in (*left_groups, *right_groups) for word in group if word.y1 > word.y0]
        gap_cost = max(1.0, (median(heights) if heights else 2.0) * 0.55)
        n, m = len(left_groups), len(right_groups)
        costs = [[0.0] * (m + 1) for _ in range(n + 1)]
        steps = [[""] * (m + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            costs[i][0], steps[i][0] = i * gap_cost, "left"
        for j in range(1, m + 1):
            costs[0][j], steps[0][j] = j * gap_cost, "right"
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                choices = (
                    (costs[i - 1][j - 1] + abs(left_centers[i - 1] - right_centers[j - 1]), "match"),
                    (costs[i - 1][j] + gap_cost, "left"),
                    (costs[i][j - 1] + gap_cost, "right"),
                )
                costs[i][j], steps[i][j] = min(choices, key=lambda choice: choice[0])
        pairs = []
        i, j = n, m
        while i or j:
            step = steps[i][j]
            if step == "match":
                pairs.append((i - 1, j - 1))
                i -= 1
                j -= 1
            elif step == "left":
                i -= 1
            else:
                j -= 1
        return list(reversed(pairs))

    def leading_clause_number(group: Sequence[Word], *, rtl: bool) -> Optional[str]:
        ordered = sorted(group, key=lambda item: item.x0, reverse=rtl)
        for word in ordered[:3]:
            token = word.text.strip()
            if re.fullmatch(r"[().]*\d{1,2}[().]*", token):
                return re.sub(r"\D", "", token)
        return None

    pages = sorted({word.page for word in words})
    output_rows = []
    for page in pages:
        page_words = [word for word in words if word.page == page]
        midpoint = page_widths.get(page, max((word.x1 for word in page_words), default=0.0)) / 2
        left_groups = _line_groups([word for word in page_words if word.x0 < midpoint])
        right_groups = _line_groups([word for word in page_words if word.x0 >= midpoint])
        pairs = []
        used_left, used_right = set(), set()
        # Numbered clauses provide a stronger row cue than slightly shifted
        # baselines, particularly when the Arabic column wraps differently.
        for left_index, left_group in enumerate(left_groups):
            number = leading_clause_number(left_group, rtl=False)
            if number is None:
                continue
            candidates = [
                (abs(center(left_group) - center(right_group)), right_index)
                for right_index, right_group in enumerate(right_groups)
                if right_index not in used_right and leading_clause_number(right_group, rtl=True) == number
            ]
            if candidates:
                _, right_index = min(candidates)
                pairs.append((left_index, right_index))
                used_left.add(left_index)
                used_right.add(right_index)
        remaining_left = [index for index in range(len(left_groups)) if index not in used_left]
        remaining_right = [index for index in range(len(right_groups)) if index not in used_right]
        pairs.extend(
            (remaining_left[left_index], remaining_right[right_index])
            for left_index, right_index in pair_rows(
                [left_groups[index] for index in remaining_left],
                [right_groups[index] for index in remaining_right],
            )
        )
        pairs.sort()
        left_to_right = {left_index: right_index for left_index, right_index in pairs}
        paired_right = {right_index for _, right_index in pairs}
        page_rows = []
        for left_index, left_group in enumerate(left_groups):
            left_text = " ".join(restore_text_layer_token(word.text) for word in sorted(left_group, key=lambda item: item.x0))
            right_index = left_to_right.get(left_index)
            right_text = ""
            row_center = center(left_group)
            if right_index is not None:
                right_group = right_groups[right_index]
                right_text = " ".join(restore_text_layer_token(word.text) for word in sorted(right_group, key=lambda item: item.x0, reverse=True))
                row_center = (row_center + center(right_group)) / 2
            page_rows.append((row_center, f"{left_text} || {right_text}" if left_text and right_text else left_text or right_text))
        for right_index, right_group in enumerate(right_groups):
            if right_index not in paired_right:
                right_text = " ".join(restore_text_layer_token(word.text) for word in sorted(right_group, key=lambda item: item.x0, reverse=True))
                page_rows.append((center(right_group), right_text))
        output_rows.extend(text for _, text in sorted(page_rows, key=lambda item: item[0]))
    return output_rows


def filter_numbered_additional_terms(text: Optional[str]) -> Optional[str]:
    """Keep only content attached to numbered Article 4 items 1–4."""
    if not text:
        return None
    selected = []
    for line in text.splitlines():
        for segment in line.split("||"):
            segment = segment.strip()
            starts = re.match(r"^[.()\s:-]*([1-4١-٤])[.()\s:-]*(.*?)\s*$", segment)
            ends = re.match(r"^(.*?)\s*[.()\s:-]*([1-4١-٤])\s*[.()\s:-]*$", segment)
            content = (starts.group(2) if starts else ends.group(1) if ends else "").strip()
            if content:
                selected.append(content)
    value = "\n".join(selected).strip()
    return value or None


def extract_additional_terms_text(words: Sequence[Word]) -> Optional[str]:
    """Return only text written beside the numbered Article 4 blank lines."""
    lines = rebuild_bilingual_lines(words)
    start = None
    selected = []
    for line in lines:
        folded = line.casefold()
        if start is None:
            if re.search(r"article\s*\(?\s*4\s*\)?", folded):
                start = True
            continue
        if re.search(r"article\s*\(?\s*5\s*\)?", folded):
            break
        selected.append(line)
    return filter_numbered_additional_terms("\n".join(selected))


def _all_text(words: Sequence[Word]) -> str:
    return "\n".join(rebuild_lines(words))


def detect_template(words: Sequence[Word]) -> Optional[str]:
    text = _all_text(words).upper()
    marker_patterns = (
        r"\bWORK\s+STYLE\b",
        r"\bPERMIT\s+TYPE\b",
        r"\bARTICLE\s*\(?\s*1\s*\)?\b",
        r"\bWORKING\s+DAYS\s+AND\s+HOURS\b",
    )
    # PDF text layers on the official forms may omit/corrupt the ministry
    # masthead. Require a form title plus multiple structural markers instead.
    form_identity = any(term in text for term in (
        "MINISTRY", "JOB OFFER", "EMPLOYMENT CONTRACT",
    ))
    if form_identity and sum(bool(re.search(pattern, text)) for pattern in marker_patterns) >= 2:
        return "mohre_form"
    return None


def _party_limits(words: Sequence[Word]) -> Optional[Tuple[int, float, float]]:
    groups = _line_groups(words)
    for start_index, group in enumerate(groups):
        line = " ".join(word.text for word in sorted(group, key=lambda item: item.x0)).casefold()
        if not re.search(r"\bit\s+is\s+on\b", line):
            continue
        page = group[0].page
        top = min(word.y0 for word in group)
        for later in groups[start_index + 1:]:
            if later[0].page != page:
                break
            later_line = " ".join(word.text for word in sorted(later, key=lambda item: item.x0)).casefold()
            if re.search(r"\barticle\s*\(?\s*1\s*\)?\b", later_line):
                return page, top, min(word.y0 for word in later)
        return None
    return None


def _party_words(words: Sequence[Word]) -> List[Word]:
    limits = _party_limits(words)
    if limits is None:
        return []
    page, top, bottom = limits
    return [word for word in words if word.page == page and top <= word.y0 < bottom]


def _has_non_label_value(words: Sequence[Word]) -> bool:
    labels = {
        "name", "nationality", "date", "of", "birth", "passport", "number", "telephone",
        "phone", "qualification", "academic", "title", "emirate", "email", "e-mail",
        "employee", "address", "sex", "gender", "2.name",
    }
    return any(restore_text_layer_token(word.text).casefold().strip(":#.-") not in labels and re.search(r"[A-Za-z\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]", restore_text_layer_token(word.text)) for word in words)


def _label_has_value(words: Sequence[Word], pattern: str) -> bool:
    text = " ".join(restore_text_layer_token(word.text) for word in words).casefold()
    return bool(re.search(pattern, text) and _has_non_label_value(words))


def _label_and_value_on_same_line(words: Sequence[Word], label_pattern: str, *, numeric: bool = False) -> bool:
    """Presence-only check for a field label and an adjacent non-empty value."""
    for group in _line_groups(words):
        tokens = [restore_text_layer_token(word.text) for word in group]
        line = " ".join(tokens).casefold()
        if not re.search(label_pattern, line):
            continue
        if numeric and any(re.search(r"\d", token) for token in tokens):
            return True
        if not numeric and _has_non_label_value(group):
            return True
    return False


def _emirate_value_present(words: Sequence[Word]) -> bool:
    """Treat a nearby filled Emirate/City box as address presence (interpretation)."""
    groups = _line_groups(words)
    centers = [median((word.y0 + word.y1) / 2 for word in group) for group in groups]
    for index, group in enumerate(groups):
        line = " ".join(restore_text_layer_token(word.text) for word in group).casefold()
        if not re.search(r"\bemirate\b", line):
            continue
        if _has_non_label_value(group):
            return True
        nearby = [
            other for other, center in enumerate(centers)
            if other != index and abs(center - centers[index]) <= 25
            and _has_non_label_value(groups[other])
        ]
        if nearby:
            return True
    return False


def derive_flags(words: Sequence[Word]) -> dict:
    """Compute only booleans and categories; never retain party values."""
    text = _all_text(words)
    head_words = words
    limits = _party_limits(words)
    if limits is not None:
        page, _, top = limits
        head_words = [word for word in words if word.page != page or word.y0 < top]
    header = _all_text(head_words).casefold()

    header_lines = rebuild_lines(head_words)[:6]
    title = " ".join(header_lines).casefold()
    compact_title = re.sub(r"[^a-z]+", "", title)
    if "parttime" in compact_title:
        work_pattern = "part-time"
    elif "fulltime" in compact_title:
        work_pattern = "full-time"
    else:
        patterns = (("temporary", "temporary"), ("flexible", "flexible"),
                    ("remote", "remote"), ("sharing", "sharing"))
        compact_header = re.sub(r"[^a-z]+", "", header)
        work_pattern = next((label for label, term in patterns if term in compact_header), None)
    if "JOB OFFER" in title.upper():
        doc_type = "offer"
    elif "EMPLOYMENT CONTRACT" in title.upper():
        doc_type = "contract"
    else:
        doc_type = None

    party = _party_words(words)
    party_text = "\n".join(" ".join(restore_text_layer_token(w.text) for w in sorted(group, key=lambda item: item.x0)) for group in _line_groups(party)).casefold()
    party_value = _has_non_label_value(party)
    nationality_present = bool(re.search(r"\bnationality\b", party_text) and party_value)
    dob_present = _label_and_value_on_same_line(party, r"\bdate\s+of\s+birth\b", numeric=True)
    passport_present = bool(re.search(r"\bpassport\b", party_text) and re.search(r"\b[A-Z]{1,2}\d{6,9}[A-Z]?\b", party_text, re.IGNORECASE))
    qualification_present = bool(re.search(r"\bqualification\b", party_text) and party_value)
    worker_name_present = _label_has_value(party, r"(?:^|\W)(?:2\s*\.\s*)?name(?:\W|$)")
    employer_name_present = bool(
        _label_has_value(party, r"(?:employer|first\s+party).{0,30}\bname\b|\bname\b.{0,30}(?:employer|first\s+party)")
        or (re.search(r"\b(?:employer|first\s+party)\b", party_text) and re.search(r"\bname\b", party_text) and party_value)
    )
    # MOHRE forms provide an Emirate but no separate employer address box. Treating
    # a filled Emirate field as an address is an interpretation for presence only.
    employer_address_present = bool(
        _label_has_value(party, r"(?:employer|first\s+party).{0,30}\baddress\b|\baddress\b.{0,30}(?:employer|first\s+party)")
        or (re.search(r"\b(?:employer|first\s+party)\b", party_text) and re.search(r"\baddress\b", party_text) and party_value)
        or _emirate_value_present(party)
    )
    return {
        "work_pattern": work_pattern,
        "doc_type": doc_type,
        "nationality_present": nationality_present,
        "date_of_birth_present": dob_present,
        "passport_present": passport_present,
        "qualification_present": qualification_present,
        "worker_name_present": worker_name_present,
        "employer_name_present": employer_name_present,
        "employer_address_present": employer_address_present,
    }


def _mask_header_values(words: Sequence[Word]) -> List[Word]:
    groups = _line_groups(words)
    masked_ids = set()
    header_labels = {"transaction", "permit", "work", "style", "job", "offer", "employment", "contract", "ministry", "of", "human", "resources"}
    for group in groups:
        ordered = sorted(group, key=lambda item: item.x0)
        for index, word in enumerate(ordered):
            label = word.text.casefold().strip(":#.-")
            if label not in {"transaction", "permit"}:
                continue
            next_label = next((i for i in range(index + 1, len(ordered)) if ordered[i].text.casefold().strip(":#.-") in header_labels), len(ordered))
            for value_word in ordered[index + 1:next_label]:
                if value_word.text.casefold().strip(":#.-") not in {"no", "number", "type", "date"}:
                    masked_ids.add(id(value_word))
    return [word for word in words if id(word) not in masked_ids]


def mask_party_block(words: Sequence[Word]) -> MaskResult:
    """Mask the anchored identity block and transaction/permit header values."""
    limits = _party_limits(words)
    if limits is None:
        return MaskResult(
            words=list(words), safe_for_llm=False,
            warnings=["Could not find both the 'It is on' and 'Article (1)' form anchors; confirm the preview before sharing."],
        )
    page, top, bottom = limits
    remaining = [word for word in words if not (word.page == page and top <= word.y0 < bottom)]
    remaining = _mask_header_values(remaining)
    return MaskResult(
        words=remaining,
        safe_for_llm=True,
        warnings=[],
        identity_block_removed=True,
        words_removed_count=max(0, len(words) - len(remaining)),
    )


def english_column(words: Sequence[Word]) -> Tuple[List[Word], List[Word]]:
    """Split the left English column from the right-side reference column by page midpoint."""
    page_widths = {}
    for word in words:
        if word.page_width:
            page_widths[word.page] = word.page_width
        else:
            page_widths[word.page] = max(page_widths.get(word.page, 0.0), word.x1)
    english, arabic_side = [], []
    for word in words:
        midpoint = page_widths.get(word.page, word.x1) / 2
        (english if word.x0 < midpoint else arabic_side).append(word)
    return english, arabic_side


def _box_bounds(box: Any) -> Optional[Tuple[float, float, float, float]]:
    try:
        points = box.tolist() if hasattr(box, "tolist") else box
        if points and isinstance(points[0], (int, float)):
            points = ((points[0], points[1]), (points[2], points[3]))
        xs = [float(point[0]) for point in points]
        ys = [float(point[1]) for point in points]
        return min(xs), min(ys), max(xs), max(ys)
    except (TypeError, ValueError, IndexError):
        return None


def _ocr_words(lines: Sequence[Any], page: int, page_size: Optional[Tuple[int, int]]) -> List[Word]:
    width = page_size[0] if page_size else None
    result = []
    for line in lines:
        bounds = _box_bounds(line.bbox)
        if bounds is None:
            continue
        x0, y0, x1, y1 = bounds
        result.append(Word(line.text, x0, y0, x1, y1, page, width))
    return result


def read_words(path: Union[str, Path], *, ocr_lines: Optional[Sequence[Sequence[Any]]] = None,
               page_sizes: Optional[Sequence[Optional[Tuple[int, int]]]] = None, engine=None) -> List[Word]:
    """Read positioned PDF words with pdfplumber, or adapt existing/local OCR boxes."""
    source = Path(path)
    ocr_lines = list(ocr_lines or [])
    page_sizes = list(page_sizes or [])
    if source.suffix.lower() == ".pdf":
        import pdfplumber

        words: List[Word] = []
        with pdfplumber.open(str(source)) as pdf:
            for page_index, page in enumerate(pdf.pages):
                if page_index < len(ocr_lines) and ocr_lines[page_index]:
                    size = page_sizes[page_index] if page_index < len(page_sizes) else (int(page.width), int(page.height))
                    words.extend(_ocr_words(ocr_lines[page_index], page_index + 1, size))
                    continue
                for item in page.extract_words():
                    words.append(Word(
                        text=item["text"], x0=float(item["x0"]), y0=float(item["top"]),
                        x1=float(item["x1"]), y1=float(item["bottom"]), page=page_index + 1,
                        page_width=float(page.width),
                    ))
        if words or ocr_lines:
            return words
        # Standalone reads can still fall back for scanned PDFs; injected OCR lines avoid a second pass.
        from app.intake.ocr import extract_document
        extracted = extract_document(source, engine=engine)
        return read_words(source, ocr_lines=extracted.ocr_lines, page_sizes=extracted.page_sizes, engine=engine)

    if not ocr_lines:
        from app.intake.ocr import extract_document
        extracted = extract_document(source, engine=engine)
        ocr_lines, page_sizes = extracted.ocr_lines, extracted.page_sizes
    page_size = page_sizes[0] if page_sizes else None
    if page_size is None:
        try:
            from PIL import Image
            with Image.open(source) as image:
                page_size = image.size
        except (OSError, ValueError):
            page_size = None
    return _ocr_words(ocr_lines[0] if ocr_lines else [], 1, page_size)
