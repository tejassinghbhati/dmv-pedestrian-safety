"""College cover, printable A4 pages, contents links and source listings."""
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Image, Paragraph, Preformatted, Table, TableStyle

from course_methods import ROOT

W, H = A4
LEFT, RIGHT = 52, W-52
WIDTH = RIGHT-LEFT
INK, SECONDARY, RULE = "#202020", "#424242", "#c8c8c8"
STUDENT = "Tejas Singh Bhati"


def fonts():
    directory = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    for name, file in [("Sans", "DejaVuSans"), ("Bold", "DejaVuSans-Bold"),
                       ("Serif", "DejaVuSerif"), ("SerifBold", "DejaVuSerif-Bold"),
                       ("Mono", "DejaVuSansMono")]:
        pdfmetrics.registerFont(TTFont(name, str(directory / (file+".ttf"))))


class Report:
    """Measure each page before drawing it in a balanced, centered A4 column."""

    def __init__(self):
        self.pages = []
        self.blocks = []

    def page(self, title, *, first=False, show_title=True):
        self.blocks = []
        page = (title, self.blocks)
        if first:
            self.pages.insert(0, page)
        else:
            self.pages.append(page)
        if show_title:
            self.paragraph(title, "SerifBold", 17, 22, 14, align=TA_CENTER)

    def paragraph(self, text, font, size, leading, gap, *, align=TA_LEFT, color=INK):
        style = ParagraphStyle("text", fontName=font, fontSize=size, leading=leading,
                               textColor=HexColor(color), alignment=align)
        self.blocks.append((Paragraph(escape(text), style), gap))

    def para(self, text, size=10.6):
        self.paragraph(text, "Sans", size, size*1.40, 7)

    def caption(self, text):
        self.paragraph(text, "Sans", 9.2, 13, 10, color=SECONDARY)

    def heading(self, text):
        self.paragraph(text, "Bold", 10.8, 15.5, 5)

    def table(self, headers, rows, widths, *, destinations=()):
        if abs(sum(widths)-WIDTH) > 1:
            raise ValueError("Table width does not match the text column")
        cells = []
        for i, row in enumerate([headers, *rows]):
            line = []
            for j, value in enumerate(row):
                align = TA_RIGHT if destinations and j == len(row)-1 else TA_LEFT
                style = ParagraphStyle("cell", fontName="Bold" if i == 0 else "Sans",
                                       fontSize=9.2, leading=13, textColor=HexColor(INK),
                                       alignment=align)
                value = escape(str(value))
                if i and destinations:
                    value = f'<link href="#page-{destinations[i-1]}">{value}</link>'
                line.append(Paragraph(value, style))
            cells.append(line)
        table = Table(cells, colWidths=widths, hAlign="CENTER")
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.6),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("LINEBELOW", (0, 0), (-1, 0), .75, HexColor(INK)),
            ("LINEBELOW", (0, 1), (-1, -1), .3, HexColor(RULE)),
        ]))
        self.blocks.append((table, 10))

    def figure(self, path):
        self.blocks.append((Image(str(path), width=WIDTH, height=WIDTH*.67), 12))

    def code(self, lines, size=8.1, leading=11.1):
        style = ParagraphStyle("code", fontName="Mono", fontSize=size, leading=leading,
                               textColor=HexColor(INK))
        self.blocks.append((Preformatted("\n".join(lines), style), 12))

    def cover(self, c, repository_url):
        def label(text, x, y, font, size, align="center"):
            c.setFillColor(HexColor(INK))
            c.setFont(font, size)
            draw = {"center": c.drawCentredString, "left": c.drawString, "right": c.drawRightString}
            draw[align](x, y, text)

        center = W/2
        c.drawImage(str(ROOT/"assets"/"iiit_sonepat.png"), center-45, H-189,
                    width=90, height=103.5, mask="auto")
        label("Indian Institute of Information Technology Sonepat", center, H-218,
              "SerifBold", 14.4)
        label("Department of Information Technology", center, H-240, "Serif", 12)
        label("Data Mining and Visualization", center, H-334, "SerifBold", 22)
        label("Practical Assignments", center, H-365, "Serif", 16)
        label("Academic Session 2026–27", center, H-390, "Serif", 11)
        author_x, faculty_x = LEFT+12, RIGHT-12
        label("Submitted By", author_x, H-476, "SerifBold", 12, "left")
        label("Submitted To", faculty_x, H-476, "SerifBold", 12, "right")
        for i, text in enumerate([STUDENT, "Roll No. 12413036", "DSA 2024–28"]):
            label(text, author_x, H-501-i*18, "Serif", 11.7, "left")
        for i, text in enumerate(["Dr. Mukesh Mann", "Faculty Incharge and Head",
                                  "Department of Information Technology"]):
            label(text, faculty_x, H-501-i*18, "Serif", 11.7, "right")

        label("GitHub repository", center, H-616, "SerifBold", 11)
        link_y = H-637
        link_size = 10.5
        half_width = pdfmetrics.stringWidth(repository_url, "Serif", link_size) / 2
        label(repository_url, center, link_y, "Serif", link_size)
        c.setStrokeColor(HexColor(SECONDARY))
        c.setLineWidth(0.45)
        c.line(center-half_width, link_y-2, center+half_width, link_y-2)
        c.linkURL(repository_url, (center-half_width, link_y-4,
                                   center+half_width, link_y+link_size), thickness=0)

    def write(self, path, title, subject, *, repository_url):
        c = Canvas(str(path), pagesize=A4, pageCompression=1)
        c.setCreator("")
        c.setTitle(title)
        c.setAuthor(STUDENT)
        c.setSubject(subject)
        c.bookmarkPage("page-1")
        c.addOutlineEntry("Cover", "page-1")
        self.cover(c, repository_url)
        c.showPage()
        for number, (title, blocks) in enumerate(self.pages, 2):
            key = f"page-{number}"
            c.bookmarkPage(key)
            c.addOutlineEntry(title, key)
            sizes = [item.wrapOn(c, WIDTH, H) for item, _ in blocks]
            total = sum(h+gap for (_, h), (_, gap) in zip(sizes, blocks)) - blocks[-1][1]
            if total > H-84:
                raise ValueError(f"Page {number} exceeds the print area ({total:.0f} pt)")
            # Give the top slightly less whitespace than the bottom for optical balance.
            top = max(42, min(146, (H-total)/2-10))
            y = H-top
            for (item, gap), (width, height) in zip(blocks, sizes):
                y -= height
                item.drawOn(c, (W-width)/2, y)
                y -= gap
            c.setFont("Serif", 9)
            c.setFillColor(HexColor(SECONDARY))
            c.drawCentredString(W/2, 28, str(number))
            c.showPage()
        c.save()


def source_listings(r, files):
    # Balance the parts of each file so that a few final lines do not get their own page.
    max_columns = int(WIDTH/pdfmetrics.stringWidth("M", "Mono", 8.1)) - 5
    lines_per_page = 62
    for file_number, path in enumerate(files):
        name = path.name
        lines = []
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            chunks = textwrap.wrap(line.expandtabs(4), width=max_columns,
                                   replace_whitespace=False, drop_whitespace=False) or [""]
            for j, chunk in enumerate(chunks):
                prefix = f"{i:3d}  " if j == 0 else "     "
                lines.append(prefix+chunk)
        pages = (len(lines)+lines_per_page-1)//lines_per_page
        for part in range(pages):
            start, end = part*len(lines)//pages, (part+1)*len(lines)//pages
            if file_number == 0 and part == 0:
                r.page("Appendix B. Python source code")
                r.heading(name)
            elif part == 0:
                r.page(name)
            else:
                r.page(f"{name} (continued {part+1})", show_title=False)
            r.code(lines[start:end])
