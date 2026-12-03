# Copyright © 2012-2023 jrnl contributors
# License: https://www.gnu.org/licenses/gpl-3.0.html

import datetime
import re
from html.parser import HTMLParser
from unittest import mock

import pytest

from jrnl.exception import JrnlException
from jrnl.journals import Entry
from jrnl.journals import Journal
from jrnl.plugins import EXPORT_FORMATS
from jrnl.plugins import get_exporter
from jrnl.plugins.fancy_exporter import check_provided_linewrap_viability
from jrnl.plugins.html_exporter import HTMLExporter
from jrnl.plugins.yaml_exporter import YAMLExporter


@pytest.fixture()
def datestr():
    yield "2020-10-20 16:59"


def build_card_header(datestr):
    top_left_corner = "┎─╮"
    content = top_left_corner + datestr
    return content


class TestFancy:
    def test_too_small_linewrap(self, datestr):
        journal = "test_journal"
        content = build_card_header(datestr)

        total_linewrap = 12

        with pytest.raises(JrnlException):
            check_provided_linewrap_viability(total_linewrap, [content], journal)


class TestYaml:
    @mock.patch("builtins.open")
    def test_export_to_nonexisting_folder(self, mock_open):
        with pytest.raises(JrnlException):
            YAMLExporter.write_file("journal", "non-existing-path")
        mock_open.assert_not_called()


VOID_ELEMENTS = {"br", "meta"}


class ElementChecker(HTMLParser):
    """Parses a page and fails as soon as its elements are not properly nested."""

    def __init__(self):
        super().__init__()
        self.open_elements = []
        self.seen_elements = set()

    def handle_starttag(self, tag, attrs):
        self.seen_elements.add(tag)
        if tag not in VOID_ELEMENTS:
            self.open_elements.append(tag)

    def handle_endtag(self, tag):
        assert self.open_elements, f"</{tag}> does not close anything"
        assert self.open_elements.pop() == tag, f"</{tag}> closes the wrong element"


def build_journal(*entries, **config):
    """Returns an in-memory journal, so that no real journal or config is touched.

    Each entry is a (date, text) tuple. Text ending in " *" is a starred entry.
    """
    journal = Journal(**config)
    for date, text in entries:
        journal.entries.append(Entry(journal, date=date, text=text))
    return journal


def entry_date(year, month, day):
    return datetime.datetime(year, month, day, 11, 11)


class TestHTML:
    def test_html_is_one_of_the_export_formats(self):
        assert "html" in EXPORT_FORMATS
        assert get_exporter("html") is HTMLExporter

    def test_journal_is_exported_as_a_complete_page(self):
        journal = build_journal((entry_date(2020, 10, 29), "A title. A body."))

        page = HTMLExporter.export_journal(journal)

        assert page.startswith("<!DOCTYPE html>\n")
        assert page.endswith("</html>\n")
        assert '<meta charset="utf-8">' in page
        assert "<title>jrnl - default</title>" in page
        assert "<style>" in page

    def test_page_is_self_contained(self):
        journal = build_journal((entry_date(2020, 10, 29), "A title. A body @tag."))

        page = HTMLExporter.export_journal(journal)

        externals = ["<script", "<link", "<img", "<iframe", "src=", "url(", "@import"]
        for external in externals:
            assert external not in page

    def test_page_is_well_formed(self):
        journal = build_journal(
            (entry_date(2020, 1, 5), "First @one\nsecond line\nthird line\n\nnew one"),
            (entry_date(2020, 2, 6), "Starred <b>entry</b> @two *\nand & more"),
            (entry_date(2021, 1, 7), "Third"),
        )
        checker = ElementChecker()

        checker.feed(HTMLExporter.export_journal(journal))
        checker.close()

        assert checker.open_elements == []
        assert {
            "html",
            "head",
            "body",
            "main",
            "article",
            "h1",
            "h2",
            "h3",
            "p",
            "br",
            "time",
            "span",
            "section",
            "ul",
            "li",
        } <= checker.seen_elements

    def test_entries_are_grouped_by_year_and_month(self):
        journal = build_journal(
            (entry_date(2020, 1, 5), "First."),
            (entry_date(2020, 1, 20), "Second."),
            (entry_date(2020, 2, 3), "Third."),
            (entry_date(2021, 1, 4), "Fourth."),
        )
        january = entry_date(2020, 1, 1).strftime("%B")
        february = entry_date(2020, 2, 1).strftime("%B")

        page = HTMLExporter.export_journal(journal)

        # January shows up again under 2021: the month heading starts over with
        # every new year, even though the month number did not change.
        headings = re.findall(r"<h[12]>(.*?)</h[12]>", page)
        assert headings == ["2020", january, february, "2021", january]

    def test_entry_shows_date_title_and_body(self):
        journal = build_journal((entry_date(2020, 10, 29), "The title. The body."))

        page = HTMLExporter.export_journal(journal)

        date = '<time datetime="2020-10-29T11:11">2020-10-29 11:11</time>'
        assert f"<h3>{date} The title.</h3>" in page
        assert "<p>The body.</p>" in page

    def test_entry_without_body_has_no_paragraph(self):
        journal = build_journal((entry_date(2020, 10, 29), "Only a title"))

        assert "<p>" not in HTMLExporter.export_journal(journal)

    def test_paragraphs_and_line_breaks_are_preserved(self):
        text = "Title\nfirst line\nsecond line\n\n\nsecond paragraph\r\nwith a break"
        journal = build_journal((entry_date(2020, 10, 29), text))

        page = HTMLExporter.export_journal(journal)

        assert (
            "<p>first line<br>\nsecond line</p>\n"
            "<p>second paragraph<br>\nwith a break</p>"
        ) in page

    def test_html_written_in_an_entry_is_escaped(self):
        title = "Tom & Jerry <b>rule</b>"
        body = "<script>alert('hi')</script> \"quoted\""
        journal = build_journal((entry_date(2020, 10, 29), f"{title}\n{body}"))

        page = HTMLExporter.export_journal(journal)

        assert "Tom &amp; Jerry &lt;b&gt;rule&lt;/b&gt;" in page
        assert "&lt;script&gt;alert(&#x27;hi&#x27;)&lt;/script&gt;" in page
        assert "&quot;quoted&quot;" in page
        assert "<script" not in page
        assert "<b>" not in page

    def test_page_titles_are_escaped(self):
        journal = build_journal(
            (entry_date(2020, 10, 29), "<i>Title</i>. Body"), name="<b>Work</b>"
        )

        journal_page = HTMLExporter.export_journal(journal)
        entry_page = HTMLExporter.export_entry(journal.entries[0])

        assert "<title>jrnl - &lt;b&gt;Work&lt;/b&gt;</title>" in journal_page
        assert "<title>2020-10-29 11:11 &lt;i&gt;Title&lt;/i&gt;.</title>" in entry_page

    def test_tags_are_highlighted(self):
        text = "Planning @work. Talk to a@b.com about @home and @work/sub."
        journal = build_journal((entry_date(2020, 10, 29), text))

        page = HTMLExporter.export_journal(journal)

        assert 'Planning <span class="tag">@work</span>.</h3>' in page
        # the same rule jrnl uses to find tags: an e-mail address is not a tag
        assert (
            'Talk to a@b.com about <span class="tag">@home</span> '
            'and <span class="tag">@work/sub</span>.'
        ) in page

    def test_tags_follow_the_configured_tag_symbols(self):
        journal = build_journal(
            (entry_date(2020, 10, 29), "Title #python and @other"), tagsymbols="#"
        )

        page = HTMLExporter.export_journal(journal)

        assert '<span class="tag">#python</span>' in page
        assert "@other" in page
        assert '<span class="tag">@other</span>' not in page

    def test_starred_entries_get_a_star(self):
        journal = build_journal(
            (entry_date(2020, 10, 29), "Not starred"),
            (entry_date(2020, 10, 30), "Starred *"),
        )

        page = HTMLExporter.export_journal(journal)

        assert page.count('class="star"') == 1
        assert "Not starred</h3>" in page
        assert 'Starred <span class="star"' in page
        assert "&#9733;</span>" in page

    def test_markup_added_by_jrnl_is_plain_ascii(self):
        # what jrnl adds around the text of the entries (star, tags, headings, style
        # sheet) never needs more than ASCII, so printing it cannot fail on a terminal
        # that is not set to UTF-8
        journal = build_journal(
            (entry_date(2020, 10, 29), "Starred title @tag *\nbody line\n\nnext one"),
            (entry_date(2021, 1, 2), "Another title"),
        )

        assert HTMLExporter.export_journal(journal).isascii()

    def test_tags_are_listed_with_their_counts(self):
        journal = build_journal(
            (entry_date(2020, 10, 1), "One @zeta @beta @alpha @solo"),
            (entry_date(2020, 10, 2), "Two @zeta @beta @alpha"),
            (entry_date(2020, 10, 3), "Three @zeta @zeta"),
        )

        page = HTMLExporter.export_journal(journal)

        item = r'<li><span class="tag">(.*?)</span> <span class="count">(\d+)</span>'
        # most used first, then alphabetical; a tag counts once per entry
        assert re.findall(item, page) == [
            ("@zeta", "3"),
            ("@alpha", "2"),
            ("@beta", "2"),
            ("@solo", "1"),
        ]

    def test_tag_list_is_left_out_when_there_are_no_tags(self):
        journal = build_journal((entry_date(2020, 10, 29), "No tags here"))

        assert 'class="tags"' not in HTMLExporter.export_journal(journal)

    def test_empty_journal_is_still_a_page(self):
        page = HTMLExporter.export_journal(Journal())

        assert page.startswith("<!DOCTYPE html>")
        assert "<article>" not in page

    def test_entry_is_a_page_for_multiple_files_and_a_fragment_otherwise(self):
        journal = build_journal((entry_date(2020, 10, 29), "A title. A body."))
        entry = journal.entries[0]

        page = HTMLExporter.export_entry(entry)
        fragment = HTMLExporter.export_entry(entry, to_multifile=False)

        date = '<time datetime="2020-10-29T11:11">2020-10-29 11:11</time>'
        assert page.startswith("<!DOCTYPE html>")
        assert f"<h1>{date} A title.</h1>" in page
        assert "<title>2020-10-29 11:11 A title.</title>" in page
        assert fragment.startswith("<article>")
        assert fragment.endswith("</article>")
        assert "<!DOCTYPE" not in fragment

    def test_export_without_a_file_returns_the_page(self):
        journal = build_journal((entry_date(2020, 10, 29), "A title. A body."))

        assert HTMLExporter.export(journal) == HTMLExporter.export_journal(journal)

    @mock.patch("jrnl.plugins.text_exporter.print_msg")
    def test_export_to_a_file(self, mock_print_msg, tmp_path):
        journal = build_journal((entry_date(2020, 10, 29), "Ação rápida 💯. Corpo."))
        path = tmp_path / "journal.html"

        HTMLExporter.export(journal, str(path))

        assert path.read_text(encoding="utf-8") == HTMLExporter.export_journal(journal)
        assert "Ação rápida 💯." in path.read_text(encoding="utf-8")

    @mock.patch("jrnl.plugins.text_exporter.print_msg")
    def test_export_to_a_directory_writes_one_page_per_entry(
        self, mock_print_msg, tmp_path
    ):
        journal = build_journal(
            (entry_date(2020, 10, 29), "First entry. Body one."),
            (entry_date(2020, 10, 30), "Second entry. Body two."),
        )

        HTMLExporter.export(journal, str(tmp_path))

        files = sorted(path.name for path in tmp_path.iterdir())
        assert files == ["2020-10-29_first-entry.html", "2020-10-30_second-entry.html"]
        first = (tmp_path / files[0]).read_text(encoding="utf-8")
        assert first.startswith("<!DOCTYPE html>")
        assert "Body one." in first
        assert "Body two." not in first
        mock_print_msg.assert_called_once()
