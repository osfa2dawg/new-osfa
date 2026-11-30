"""Every page and API endpoint is behind login. One table, so a new URL that
forgets its decorator / permission class is easy to add here."""
import pytest

pytestmark = pytest.mark.integration

API_ENDPOINTS = [
    ("get", "/api/requests/"),
    ("post", "/api/requests/"),
    ("get", "/api/requests/1"),
    ("patch", "/api/requests/1"),
    ("delete", "/api/requests/1"),
    ("post", "/api/requests/signature/1/1"),
    ("get", "/api/users/1"),
    ("get", "/api/users/by-department"),
    ("get", "/api/users/by-user-type"),
    ("get", "/api/users/requestors"),
    ("get", "/api/users/programmers"),
    ("get", "/api/notaries/"),
    ("get", "/api/example/"),
    ("get", "/api/example/1/"),
]

LOGIN_REQUIRED_PAGES = [
    "/",
    "/notaries/",
    "/links/",
    "/employee-directory/",
    "/requests/",
    "/requests/form/add",
    "/requests/form/view/1",
]


@pytest.mark.parametrize("method,url", API_ENDPOINTS)
def test_api_rejects_anonymous(anon_api, db, method, url):
    response = getattr(anon_api, method)(url)
    assert response.status_code == 403


@pytest.mark.parametrize("url", LOGIN_REQUIRED_PAGES)
def test_pages_redirect_anonymous_to_login(client, db, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"] == f"/login/?next={url}"


def test_api_requires_csrf_for_session_writes(make_user, make_request):
    """Session-authenticated writes need the X-CSRFToken header the templates send."""
    from django.test import Client

    user = make_user()
    req = make_request()
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)

    assert client.delete(f"/api/requests/{req.pk}").status_code == 403

    client.get("/requests/")  # page render sets the csrftoken cookie
    token = client.cookies["csrftoken"].value
    assert client.delete(f"/api/requests/{req.pk}", headers={"X-CSRFToken": token}).status_code == 204
