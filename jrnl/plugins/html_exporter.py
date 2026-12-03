# Copyright © 2012-2023 jrnl contributors
# License: https://www.gnu.org/licenses/gpl-3.0.html

import html
from typing import TYPE_CHECKING

from jrnl.plugins.text_exporter import TextExporter
from jrnl.plugins.util import get_tags_count

if TYPE_CHECKING:
    from jrnl.journals import Entry
    from jrnl.journals import Journal

# The star is written as a character reference, so the markup that jrnl itself adds
# is plain ASCII and cannot fail on a terminal that does not know "★".
STAR = (
    '<span class="star" role="img" aria-label="Starred" title="Starred">'
    "&#9733;</span>"
)

# Embedded in every exported page so the file can be opened anywhere as it is.
PAGE_STYLE = """\
:root {
  color-scheme: light dark;
  --fg: #1f2328;
  --muted: #59636e;
  --bg: #ffffff;
  --border: #d1d9e0;
  --accent: #0550ae;
  --tag-bg: #ddf4ff;
  --star: #9a6700;
}
@media (prefers-color-scheme: dark) {
  :root {
    --fg: #e6edf3;
    --muted: #9198a1;
    --bg: #0d1117;
    --border: #3d444d;
    --accent: #79c0ff;
    --tag-bg: #16304f;
    --star: #e3b341;
  }
}
body {
  margin: 0;
  background: var(--bg);
  color: var(--fg);
  font: 16px/1.6 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
}
main {
  max-width: 46rem;
  margin: 0 auto;
  padding: 1rem 1rem 4rem;
  overflow-wrap: anywhere;
}
h1 {
  margin: 2.5rem 0 0.75rem;
  padding-bottom: 0.3rem;
  border-bottom: 1px solid var(--border);
}
h2 {
  margin: 2rem 0 0.5rem;
  color: var(--muted);
}
article {
  margin: 1.5rem 0;
}
article h1,
article h3 {
  margin: 0 0 0.5rem;
  padding: 0;
  border: 0;
  font-size: 1.15rem;
}
article time {
  margin-right: 0.5rem;
  color: var(--muted);
  font-size: 0.85rem;
  font-weight: normal;
  font-variant-numeric: tabular-nums;
}
p {
  margin: 0.5rem 0;
}
.tag {
  padding: 0.05rem 0.45rem;
  border-radius: 1rem;
  background: var(--tag-bg);
  color: var(--accent);
  font-size: 0.9em;
}
.star {
  color: var(--star);
}
.tags ul {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.count {
  color: var(--muted);
  font-size: 0.85em;
}
"""


class HTMLExporter(TextExporter):
    """This Exporter can convert entries and journals into HTML."""

    names = ["html"]
    extension = "html"

    @classmethod
    def export_entry(cls, entry: "Entry", to_multifile: bool = True) -> str:
        """Returns an HTML representation of a single entry.

        When exporting to a directory (``to_multifile``) every entry is a complete
        page of its own. Otherwise only the ``<article>`` element is returned, so
        it can be placed inside the page of an entire journal.
        """
        if not to_multifile:
            return cls._article(entry, heading_level=3)

        date_str = entry.date.strftime(entry.journal.config["timeformat"])
        page_title = f"{date_str} {entry.title}"
        return cls._page(page_title, cls._article(entry, heading_level=1))

    @classmethod
    def export_journal(cls, journal: "Journal") -> str:
        """Returns an HTML page with an entire journal, grouped by year and month,
        followed by a list of all tags and how many entries use each one."""
        blocks = []
        year, month = None, None
        for entry in journal.entries:
            if entry.date.year != year:
                year, month = entry.date.year, None
                blocks.append(f"<h1>{year}</h1>")
            if entry.date.month != month:
                month = entry.date.month
                month_name = html.escape(entry.date.strftime("%B"))
                blocks.append(f"<h2>{month_name}</h2>")
            blocks.append(cls.export_entry(entry, to_multifile=False))

        # Most used tags first; tags used the same number of times in alphabetical order
        tag_counts = sorted(
            get_tags_count(journal), key=lambda item: (-item[0], item[1])
        )
        if tag_counts:
            blocks.append(cls._tag_list(tag_counts))

        return cls._page(f"jrnl - {journal.name}", "\n".join(blocks))

    @classmethod
    def _page(cls, title: str, content: str) -> str:
        """Wraps content in a complete, self-contained HTML page.

        The Content-Security-Policy forbids scripts and any external resource. Text
        is always escaped as well, so it is a second layer of protection for pages
        that are opened straight from disk.
        """
        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
      content="default-src 'none'; style-src 'unsafe-inline'">
<title>{html.escape(title)}</title>
<style>
{PAGE_STYLE}</style>
</head>
<body>
<main>
{content}
</main>
</body>
</html>
"""

    @classmethod
    def _article(cls, entry: "Entry", heading_level: int) -> str:
        """Returns the ``<article>`` element of a single entry."""
        config = entry.journal.config
        date_str = html.escape(entry.date.strftime(config["timeformat"]))
        iso_date = entry.date.isoformat(timespec="minutes")
        title = cls._render_text(entry.title, entry)
        star = f" {STAR}" if entry.starred else ""

        heading = (
            f"<h{heading_level}>"
            f'<time datetime="{iso_date}">{date_str}</time> {title}{star}'
            f"</h{heading_level}>"
        )

        parts = ["<article>", heading]
        body = cls._render_paragraphs(entry.body, entry)
        if body:
            parts.append(body)
        parts.append("</article>")
        return "\n".join(parts)

    @classmethod
    def _render_paragraphs(cls, text: str, entry: "Entry") -> str:
        """Turns text into ``<p>`` elements: blank lines separate paragraphs and
        single line breaks inside a paragraph become ``<br>``."""
        paragraphs = []
        lines = []
        for line in cls._render_text(text, entry).splitlines():
            if line.strip():
                lines.append(line.rstrip())
            elif lines:
                paragraphs.append(lines)
                lines = []
        if lines:
            paragraphs.append(lines)

        return "\n".join(
            "<p>" + "<br>\n".join(paragraph) + "</p>" for paragraph in paragraphs
        )

    @staticmethod
    def _render_text(text: str, entry: "Entry") -> str:
        """Escapes text for HTML and highlights its tags.

        Tags are found with the same expression jrnl uses everywhere else, which
        respects the ``tagsymbols`` of the journal. Everything outside the tags is
        escaped as well, so HTML written in an entry is shown as text and never run.
        """
        tag_regex = entry.tag_regex(entry.journal.config["tagsymbols"])
        parts = []
        position = 0
        for match in tag_regex.finditer(text):
            start, end = match.span(1)
            parts.append(html.escape(text[position:start]))
            parts.append(f'<span class="tag">{html.escape(text[start:end])}</span>')
            position = end
        parts.append(html.escape(text[position:]))
        return "".join(parts)

    @staticmethod
    def _tag_list(tag_counts: list[tuple[int, str]]) -> str:
        """Returns the section that lists every tag with its number of entries."""
        items = "\n".join(
            f'<li><span class="tag">{html.escape(tag)}</span> '
            f'<span class="count">{count}</span></li>'
            for count, tag in tag_counts
        )
        return (
            '<section class="tags">\n'
            "<h1>Tags</h1>\n"
            "<ul>\n"
            f"{items}\n"
            "</ul>\n"
            "</section>"
        )
