"""Handbook (Wagtail pages) views and the DokuWiki import command."""
import pytest
from django.core.management import call_command
from wagtail.models import Page

from handbook.management.commands import import_handbook
from handbook.models import HandbookPage

pytestmark = pytest.mark.integration


@pytest.fixture
def handbook_root(db):
    root = Page.get_first_root_node()
    return root.add_child(instance=HandbookPage(title="Handbook", slug="handbook-root"))


@pytest.fixture
def add_page(handbook_root):
    def _add(title, body="", live=True):
        page = HandbookPage(title=title, body=body, live=live)
        handbook_root.add_child(instance=page)
        return page

    return _add


class TestHome:
    def test_lists_only_live_pages_alphabetically(self, client, add_page):
        add_page("Zebra policy")
        add_page("Absence policy")
        add_page("Draft policy", live=False)

        response = client.get("/handbook/")

        titles = [p.title for p in response.context["pages"]]
        assert "Draft policy" not in titles
        assert titles.index("Absence policy") < titles.index("Zebra policy")

    def test_search_matches_title_or_body(self, client, add_page):
        add_page("Leave", body="<p>vacation rules</p>")
        add_page("Parking", body="<p>lots</p>")
        add_page("Vacation FAQ")

        response = client.get("/handbook/", {"q": "vacation"})

        assert sorted(p.title for p in response.context["pages"]) == ["Leave", "Vacation FAQ"]
        assert b"2 page(s) found for <strong>vacation</strong>" in response.content

    def test_search_query_is_escaped(self, client, handbook_root):
        response = client.get("/handbook/", {"q": "<script>x</script>"})
        assert b"<script>x</script>" not in response.content


class TestPage:
    def test_renders_body(self, client, add_page):
        page = add_page("Dress code", body="<p>Business casual</p>")
        response = client.get(f"/handbook/{page.slug}/")
        assert b"Business casual" in response.content

    def test_unpublished_page_is_404(self, client, add_page):
        page = add_page("Secret", live=False)
        assert client.get(f"/handbook/{page.slug}/").status_code == 404


class TestImportCommand:
    @pytest.fixture
    def source_dir(self, tmp_path, monkeypatch):
        real_path = import_handbook.Path
        monkeypatch.setattr(import_handbook, "Path", lambda _hardcoded: real_path(tmp_path))
        return tmp_path

    def test_converts_dokuwiki_markup_and_publishes(self, handbook_root, source_dir):
        (source_dir / "dress_code.txt").write_text(
            "====== Dress ======\n===== Fridays =====\n**Jeans** ok", encoding="utf-8"
        )

        call_command("import_handbook", stdout=open(source_dir / "out.log", "w"))

        page = HandbookPage.objects.get(title="Dress Code")
        assert page.live
        assert page.get_parent().specific == handbook_root
        assert "<h1>Dress</h1>" in page.body
        assert "<h2>Fridays</h2>" in page.body
        assert "<strong>Jeans</strong>" in page.body

    def test_skips_pages_that_already_exist(self, handbook_root, add_page, source_dir):
        add_page("Dress Code", body="original")
        (source_dir / "dress-code.txt").write_text("new", encoding="utf-8")

        call_command("import_handbook", stdout=open(source_dir / "out.log", "w"))

        assert HandbookPage.objects.filter(title="Dress Code").count() == 1
        assert HandbookPage.objects.get(title="Dress Code").body == "original"
