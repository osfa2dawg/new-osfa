"""/api/requests/* — the endpoints behind templates/info_requests/*.

Payloads mirror what form.html actually sends: multipart form data where
id lists are JSON strings and the unused complete_date field is the string
"null".
"""
import datetime
import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from library.models import OsfaRequests, OsfaRequestsAttachments, OsfaRequestUser

pytestmark = pytest.mark.integration

TODAY = datetime.date.today()


def form_payload(**overrides):
    """What form.html's submit handler builds for a new request."""
    data = {
        "subject": "Need a report",
        "number": "20260001",
        "deadline": "2026-02-01",
        "deadline_select": "",
        "request_date": "2026-01-15",
        "priority": "H",
        "source": "OSFA",
        "department": "Loans",
        "program": "",
        "status": "P",
        "comment": "Details",
        "delete_date": "",
        "complete_date": "null",
    }
    data.update(overrides)
    return data


def linked_user_ids(request_obj):
    return set(OsfaRequestUser.objects.filter(request=request_obj).values_list("user_id", flat=True))


# --------------------------------------------------------------------- list

class TestList:
    def test_newest_request_date_first_with_nested_users(self, api, user, make_request):
        old = make_request(request_date="2025-01-01")
        new = make_request(request_date="2026-06-01")
        OsfaRequestUser.objects.create(user=user, request=new)

        payload = api.get("/api/requests/").json()

        assert [r["id"] for r in payload] == [new.pk, old.pk]
        assert payload[0]["osfarequestuser_set"][0]["user"]["id"] == user.pk
        assert payload[0]["osfarequestuser_set"][0]["request_signed"] is None


# ------------------------------------------------------------------- create

class TestCreate:
    def test_creates_request_from_form_data(self, api):
        response = api.post("/api/requests/", form_payload(), format="multipart")

        assert response.status_code == 201
        obj = OsfaRequests.objects.get(number=20260001)
        assert obj.subject == "Need a report"
        assert obj.request_date == datetime.date(2026, 1, 15)
        assert obj.deadline == "2026-02-01"
        assert obj.delete_date is None
        assert obj.complete_date is None

    def test_missing_status_defaults_to_pending(self, api):
        api.post("/api/requests/", form_payload(status=""), format="multipart")
        assert OsfaRequests.objects.get().status == "P"

    def test_completed_status_stamps_complete_date(self, api):
        api.post("/api/requests/", form_payload(status="C"), format="multipart")
        assert OsfaRequests.objects.get().complete_date == TODAY

    def test_asap_radio_used_when_no_deadline_date(self, api):
        api.post("/api/requests/", form_payload(deadline="", deadline_select="ASAP"), format="multipart")
        assert OsfaRequests.objects.get().deadline == "ASAP"

    def test_links_selected_users_and_all_requestor_admins(self, api, make_user):
        requestor = make_user(isRequestor=True)
        admin = make_user(isRequestorAdmin=True)
        bystander = make_user()

        api.post(
            "/api/requests/",
            form_payload(requesting_user_ids=json.dumps([requestor.pk])),
            format="multipart",
        )

        ids = linked_user_ids(OsfaRequests.objects.get())
        assert ids == {requestor.pk, admin.pk}
        assert bystander.pk not in ids

    def test_saves_uploaded_attachments_under_request_number(self, api, user):
        files = [
            SimpleUploadedFile("a.txt", b"one"),
            SimpleUploadedFile("b.txt", b"two"),
        ]
        api.post("/api/requests/", {**form_payload(), "attachments": files}, format="multipart")

        attachments = OsfaRequestsAttachments.objects.order_by("original_name")
        assert [a.original_name for a in attachments] == ["a.txt", "b.txt"]
        assert all(a.uploaded_by == user for a in attachments)
        assert attachments[0].file.name.startswith("osfa_requests/20260001/")
        assert attachments[0].file.read() == b"one"

    def test_empty_file_input_part_is_ignored(self, api):
        """form.html's FormData includes the native (empty) file input as a
        nameless part alongside the real files."""
        from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart

        body = encode_multipart(BOUNDARY, {**form_payload(), "attachments": [SimpleUploadedFile("real.txt", b"x")]})
        empty_browser_part = (
            f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="attachments"; filename=""\r\n'
            "Content-Type: application/octet-stream\r\n\r\n\r\n"
        ).encode()
        response = api.generic("POST", "/api/requests/", empty_browser_part + body, content_type=MULTIPART_CONTENT)

        assert response.status_code == 201
        assert list(OsfaRequestsAttachments.objects.values_list("original_name", flat=True)) == ["real.txt"]

    def test_logs_creation_with_user_name(self, api):
        api.post("/api/requests/", form_payload(), format="multipart")
        assert "TESS" in OsfaRequests.objects.get().log
        assert "created request" in OsfaRequests.objects.get().log

    @pytest.mark.parametrize("field", ["subject", "number", "request_date"])
    def test_missing_required_field_is_rejected(self, api, field):
        response = api.post("/api/requests/", form_payload(**{field: ""}), format="multipart")

        assert response.status_code == 400
        assert not OsfaRequests.objects.exists()

    def test_duplicate_number_is_rejected(self, api, make_request):
        make_request(number=20260001)
        response = api.post("/api/requests/", form_payload(), format="multipart")
        assert response.status_code == 400
        assert "number" in response.json()


# ------------------------------------------------------------------- detail

class TestRetrieveAndDelete:
    def test_get_returns_request_with_attachments(self, api, user, make_request):
        req = make_request(subject="Hello")
        OsfaRequestsAttachments.objects.create(request=req, uploaded_by=user, original_name="x.pdf", file="osfa_requests/x.pdf")

        payload = api.get(f"/api/requests/{req.pk}").json()

        assert payload["subject"] == "Hello"
        assert payload["requests_attachments"][0]["original_name"] == "x.pdf"

    def test_missing_request_is_404(self, api):
        assert api.get("/api/requests/999999").status_code == 404

    def test_delete_removes_request_and_its_links(self, api, user, make_request):
        req = make_request()
        OsfaRequestUser.objects.create(user=user, request=req)
        OsfaRequestsAttachments.objects.create(request=req, original_name="x", file="x")

        assert api.delete(f"/api/requests/{req.pk}").status_code == 204
        assert not OsfaRequests.objects.filter(pk=req.pk).exists()
        assert not OsfaRequestUser.objects.filter(request_id=req.pk).exists()
        assert not OsfaRequestsAttachments.objects.filter(request_id=req.pk).exists()


# -------------------------------------------------------------------- patch

class TestPatch:
    def test_updates_fields(self, api, make_request):
        req = make_request(subject="Original subject")

        response = api.patch(f"/api/requests/{req.pk}", {"subject": "Updated subject", "status": "W"}, format="json")

        assert response.status_code == 200
        req.refresh_from_db()
        assert (req.subject, req.status) == ("Updated subject", "W")

    def test_unchanged_fields_keep_their_values(self, api, make_request):
        req = make_request(priority="H", source="OSFA", department="Loans")

        api.patch(f"/api/requests/{req.pk}", {"subject": "New"}, format="json")

        req.refresh_from_db()
        assert (req.priority, req.source, req.department) == ("H", "OSFA", "Loans")

    def test_form_completing_request_stamps_complete_date(self, api, make_request):
        req = make_request()
        api.patch(f"/api/requests/{req.pk}", form_payload(status="C", number=str(req.number)), format="multipart")
        req.refresh_from_db()
        assert req.complete_date == TODAY

    def test_logs_each_changed_field_once(self, api, make_request):
        req = make_request(subject="Old", priority="L")

        api.patch(f"/api/requests/{req.pk}", {"subject": "New", "priority": "L"}, format="json")

        req.refresh_from_db()
        assert "subject: New" in req.log
        assert "priority" not in req.log  # unchanged value is not logged
        assert req.log.startswith("TESS [")

    def test_no_log_entry_when_nothing_changed(self, api, make_request):
        req = make_request(subject="Same")
        api.patch(f"/api/requests/{req.pk}", {"subject": "Same"}, format="json")
        req.refresh_from_db()
        assert not req.log

    def test_adds_new_users_keeps_existing_and_logs_additions(self, api, make_user, make_request):
        req = make_request()
        existing, new = make_user(), make_user()
        OsfaRequestUser.objects.create(user=existing, request=req)

        api.patch(
            f"/api/requests/{req.pk}",
            {"requesting_user_ids": json.dumps([str(existing.pk), str(new.pk)])},
            format="json",
        )

        assert linked_user_ids(req) == {existing.pk, new.pk}
        req.refresh_from_db()
        assert f"users added: {new.pk}" in req.log

    def test_unchecked_users_are_unlinked_but_admins_stay(self, api, make_user, make_request):
        req = make_request()
        keep, drop = make_user(), make_user()
        admin = make_user(isRequestorAdmin=True)
        for u in (keep, drop, admin):
            OsfaRequestUser.objects.create(user=u, request=req)

        api.patch(f"/api/requests/{req.pk}", {"requesting_user_ids": json.dumps([keep.pk])}, format="json")

        assert linked_user_ids(req) == {keep.pk, admin.pk}

    def test_existing_signature_survives_edit(self, api, make_user, make_request):
        req = make_request()
        signer = make_user()
        signed_at = datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc)
        OsfaRequestUser.objects.create(user=signer, request=req, request_signed=signed_at)

        api.patch(f"/api/requests/{req.pk}", {"subject": "x", "requesting_user_ids": json.dumps([signer.pk])}, format="json")

        assert OsfaRequestUser.objects.get(request=req, user=signer).request_signed == signed_at

    @pytest.mark.xfail(strict=True, reason=(
        "BUG: a PATCH that omits requesting_user_ids treats it as an empty "
        "selection and unlinks every non-admin user (losing their signatures). "
        "form.html omits the field when no checkbox is ticked."
    ))
    def test_patch_without_user_ids_leaves_users_alone(self, api, make_user, make_request):
        req = make_request()
        u = make_user()
        OsfaRequestUser.objects.create(user=u, request=req)

        api.patch(f"/api/requests/{req.pk}", {"status": "W"}, format="json")

        assert linked_user_ids(req) == {u.pk}

    def test_removes_attachments_sent_as_json_string(self, api, make_request):
        req = make_request()
        a = OsfaRequestsAttachments.objects.create(request=req, original_name="a", file="a")
        b = OsfaRequestsAttachments.objects.create(request=req, original_name="b", file="b")

        api.patch(
            f"/api/requests/{req.pk}",
            form_payload(number=str(req.number), remove_attachment_ids=json.dumps([a.pk])),
            format="multipart",
        )

        assert list(req.requests_attachments.values_list("pk", flat=True)) == [b.pk]
        req.refresh_from_db()
        assert f"attachments removed: {a.pk}" in req.log

    def test_cannot_remove_another_requests_attachment(self, api, make_request):
        req, other = make_request(), make_request()
        foreign = OsfaRequestsAttachments.objects.create(request=other, original_name="f", file="f")

        api.patch(f"/api/requests/{req.pk}", {"remove_attachment_ids": [foreign.pk]}, format="json")

        assert OsfaRequestsAttachments.objects.filter(pk=foreign.pk).exists()

    def test_uploads_new_attachments(self, api, user, make_request):
        req = make_request()

        api.patch(
            f"/api/requests/{req.pk}",
            {**form_payload(number=str(req.number)), "attachments": [SimpleUploadedFile("new.txt", b"n")]},
            format="multipart",
        )

        att = req.requests_attachments.get()
        assert (att.original_name, att.uploaded_by) == ("new.txt", user)
        req.refresh_from_db()
        assert "attachments added" in req.log

    def test_invalid_value_is_rejected(self, api, make_request):
        req = make_request()
        response = api.patch(f"/api/requests/{req.pk}", {"request_date": "not-a-date"}, format="json")
        assert response.status_code == 400

    def test_missing_request_is_404(self, api):
        assert api.patch("/api/requests/999999", {"subject": "x"}, format="json").status_code == 404


# --------------------------------------------------------------------- sign

class TestSign:
    def test_marks_linked_user_signed(self, api, user, make_request):
        req = make_request()
        link = OsfaRequestUser.objects.create(user=user, request=req)

        response = api.post(f"/api/requests/signature/{req.pk}/{user.pk}")

        assert response.status_code == 200
        link.refresh_from_db()
        assert link.request_signed is not None
        assert response.json()["status"] == "ok"
        assert response.json()["request_signed"]

    def test_user_not_on_request_is_404(self, api, user, make_request):
        req = make_request()
        assert api.post(f"/api/requests/signature/{req.pk}/{user.pk}").status_code == 404

    def test_get_not_allowed(self, api, user, make_request):
        req = make_request()
        OsfaRequestUser.objects.create(user=user, request=req)
        assert api.get(f"/api/requests/signature/{req.pk}/{user.pk}").status_code == 405
