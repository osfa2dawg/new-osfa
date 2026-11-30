"""Server-rendered pages: login/logout, info_home, info_requests."""
import pytest

from library.models import OsfaLinks, OsfaLinksCategory

pytestmark = pytest.mark.integration


class TestLogin:
    def test_form_renders(self, client, db):
        response = client.get("/login/")
        assert response.status_code == 200
        assert b'name="username"' in response.content

    def test_valid_credentials_log_in_and_redirect_home(self, client, make_user):
        make_user(username="ada", password="s3cret")

        response = client.post("/login/", {"username": "ada", "password": "s3cret"})

        assert response.status_code == 302
        assert response["Location"] == "/"
        assert client.get("/").status_code == 200

    def test_invalid_credentials_show_error(self, client, make_user):
        make_user(username="ada", password="s3cret")

        response = client.post("/login/", {"username": "ada", "password": "wrong"})

        assert response.status_code == 200
        assert b"Invalid Credentials" in response.content
        assert "_auth_user_id" not in client.session

    def test_logout_ends_session(self, logged_in):
        response = logged_in.get("/logout/")

        assert response["Location"] == "/login/"
        assert logged_in.get("/").status_code == 302


@pytest.mark.parametrize("url,template", [
    ("/", "info_home/home.html"),
    ("/notaries/", "info_home/notaries.html"),
    ("/employee-directory/", "info_home/employee_directory.html"),
    ("/requests/", "info_requests/home.html"),
])
def test_static_pages_render(logged_in, url, template):
    response = logged_in.get(url)
    assert response.status_code == 200
    assert template in [t.name for t in response.templates]


def test_nav_shows_user_initials(logged_in):
    assert b"TT" in logged_in.get("/").content


class TestLinks:
    def test_categories_and_links_alphabetical(self, logged_in):
        tools = OsfaLinksCategory.objects.create(category="Tools")
        banner = OsfaLinksCategory.objects.create(category="Banner")
        OsfaLinks.objects.create(link_text="Zeta", link_url="https://z.example", category=tools)
        OsfaLinks.objects.create(link_text="Alpha", link_url="https://a.example", category=tools)

        response = logged_in.get("/links/")

        categories = list(response.context["categories"])
        assert categories == [banner, tools]
        assert [link.link_text for link in categories[1].links.all()] == ["Alpha", "Zeta"]
        assert b"No links in this category." in response.content  # Banner is empty

    def test_no_categories_message(self, logged_in):
        assert b"No link categories available." in logged_in.get("/links/").content


class TestRequestForm:
    def test_add_gets_next_number(self, logged_in, make_request):
        make_request(number=20260041)

        response = logged_in.get("/requests/form/add")

        assert response.context["action"] == "add"
        assert response.context["new_number"] == "2026-0042"
        assert b'const new_number = "2026-0042"' in response.content

    @pytest.mark.parametrize("action", ["view", "edit", "delete"])
    def test_actions_with_id_pass_id_to_page(self, logged_in, action):
        response = logged_in.get(f"/requests/form/{action}/12")

        assert response.status_code == 200
        assert response.context["action"] == action
        assert b'const requestId = "12"' in response.content

    def test_unknown_action_is_404(self, logged_in):
        assert logged_in.get("/requests/form/destroy").status_code == 404
