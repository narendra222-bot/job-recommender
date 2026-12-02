from dataclasses import asdict, dataclass, field


@dataclass
class Line:
    """One line of resume text, in reading order."""

    text: str
    page: int = 0
    column: str = "single"  # single / left / right / full
    bbox: tuple[float, float, float, float] | None = None
    size: float = 0.0  # biggest font size on the line (0 if unknown)
    bold: bool = False  # True if the whole line is bold
    style_heading: bool = False  # DOCX "Heading" style


@dataclass
class Section:
    name: str  # canonical, e.g. "skills", or "other"
    heading: str  # as written in the resume
    detected_by: str  # dictionary / formatting / start
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines).strip()


@dataclass
class ParseResult:
    file_type: str
    lines: list[Line]
    sections: list[Section]
    warnings: list[str]
    contact: dict
    pages: list[dict]  # per-page info, e.g. {"page": 0, "columns": 2, "gutter_x": 300.5}

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)

    def debug(self) -> dict:
        return {"pages": self.pages, "lines": [asdict(line) for line in self.lines]}
