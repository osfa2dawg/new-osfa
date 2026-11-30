"""Project-wide guards: migrations in sync, Django system checks, admin pages load."""
from io import StringIO

import pytest
from django.contrib import admin
from django.core.exceptions import FieldError
from django.core.management import call_command
from django.urls import reverse

pytestmark = pytest.mark.integration


def test_no_missing_migrations(db):
    out = StringIO()
    try:
        call_command("makemigrations", "--check", "--dry-run", stdout=out)
    except SystemExit:
        pytest.fail(f"Model changes without a migration:\n{out.getvalue()}")


def test_system_checks_pass():
    call_command("check", fail_level="ERROR")


LOCAL_ADMIN_MODELS = [
    model for model in admin.site._registry
    if model._meta.app_label == "library"
]


@pytest.fixture
def admin_client(client, make_user):
    client.force_login(make_user(is_staff=True, is_superuser=True))
    return client


@pytest.mark.parametrize("model", LOCAL_ADMIN_MODELS, ids=lambda m: m.__name__)
def test_admin_changelist_and_add_pages_load(admin_client, model):
    opts = model._meta
    assert admin_client.get(reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")).status_code == 200
    assert admin_client.get(reverse(f"admin:{opts.app_label}_{opts.model_name}_add")).status_code == 200


@pytest.mark.xfail(strict=True, raises=FieldError, reason=(
    "BUG: OsfaUserAdmin.search_fields contains 'user_type' (a ForeignKey), "
    "so any search in the user admin raises FieldError. Use 'user_type__name'."
))
def test_admin_user_search(admin_client):
    response = admin_client.get(reverse("admin:library_osfauser_changelist"), {"q": "ada"})
    assert response.status_code == 200
