"""Shared fixtures for the Python test suite."""
import itertools

import pytest
from rest_framework.test import APIClient

from library.models import OsfaRequests, OsfaUser


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Migration 0013 seeds real staff accounts into every new DB.

    Remove them once per session so each test starts from a known-empty user
    table (otherwise e.g. the seeded requestor admins get auto-attached to
    every request and skew counts).
    """
    with django_db_blocker.unblock():
        OsfaUser.objects.all().delete()


_counter = itertools.count(1)


@pytest.fixture
def make_user(db):
    def _make_user(**fields):
        fields.setdefault("username", f"user{next(_counter)}")
        password = fields.pop("password", "pw")
        return OsfaUser.objects.create_user(password=password, **fields)

    return _make_user


@pytest.fixture
def make_request(db):
    def _make_request(**fields):
        fields.setdefault("number", 20260000 + next(_counter))
        fields.setdefault("request_date", "2026-01-15")
        fields.setdefault("subject", "A request")
        fields.setdefault("status", "P")
        return OsfaRequests.objects.create(**fields)

    return _make_request


@pytest.fixture
def user(make_user):
    return make_user(username="tester", first_name="Tess", last_name="Ter")


@pytest.fixture
def api(user):
    """DRF client authenticated as `user`."""
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def anon_api():
    return APIClient()


@pytest.fixture
def logged_in(client, user):
    """Django test client with a real session for `user`."""
    client.force_login(user)
    return client
