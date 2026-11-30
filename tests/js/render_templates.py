"""
Render the real Django templates to static HTML for the JS tests.

The inline <script> blocks in the templates contain Django tags
({{ user.id }}, {{ action }}, ...), so the JS can only be tested after Django
has rendered it. This script renders each page variant with a fixed context
and writes it to tests/js/.rendered/<name>.html. No database is used.

Run automatically by vitest's globalSetup; can also be run by hand:
    .venv\\Scripts\\python tests\\js\\render_templates.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / ".rendered"

sys.path.insert(0, str(ROOT))
os.environ["DJANGO_SETTINGS_MODULE"] = "tests.settings"

import django  # noqa: E402

django.setup()

from django.template.loader import render_to_string  # noqa: E402
from django.test import RequestFactory  # noqa: E402

from library.models import OsfaUser  # noqa: E402

# Kept in sync with tests/js/fixtures.js
CURRENT_USER = dict(id=7, username="tester", first_name="Tess", last_name="Ter")


def make_user(**flags):
    return OsfaUser(**CURRENT_USER, **flags)


def render(template, path, user, context=None):
    request = RequestFactory().get(path)
    request.user = user
    return render_to_string(template, {"user": user, **(context or {})}, request=request)


VARIANTS = {
    "requests_home": ("info_requests/home.html", "/requests/", {}, {}),
    "form_add": ("info_requests/form.html", "/requests/form/add",
                 {"isRequestor": True}, {"action": "add", "new_number": "2026-0042"}),
    "form_edit": ("info_requests/form.html", "/requests/form/edit/5",
                  {"isRequestor": True}, {"action": "edit", "id": 5}),
    "form_edit_non_requestor": ("info_requests/form.html", "/requests/form/edit/5",
                                {}, {"action": "edit", "id": 5}),
    "form_view": ("info_requests/form.html", "/requests/form/view/5",
                  {"isRequestor": True}, {"action": "view", "id": 5}),
    "notaries": ("info_home/notaries.html", "/notaries/", {}, {}),
    "employee_directory": ("info_home/employee_directory.html", "/employee-directory/", {}, {}),
    "home": ("info_home/home.html", "/", {}, {}),
}


def main():
    OUT.mkdir(exist_ok=True)
    for name, (template, path, flags, context) in VARIANTS.items():
        html = render(template, path, make_user(**flags), context)
        (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    print(f"Rendered {len(VARIANTS)} templates to {OUT}")


if __name__ == "__main__":
    main()
