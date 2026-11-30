"""Model helpers and serializer shapes the front-end templates depend on."""
from types import SimpleNamespace

from library.models import OsfaLiveStatus, osfa_attachment_upload_path
from library.serializers import OsfaUserSerializer


def test_attachment_upload_path_groups_by_request_number():
    instance = SimpleNamespace(request=SimpleNamespace(number=20260005))
    assert osfa_attachment_upload_path(instance, "scan.pdf") == "osfa_requests/20260005/scan.pdf"


class TestOsfaUserSerializer:
    def test_user_without_department_or_status(self, make_user):
        """DRF *omits* dotted-source fields when the FK is null (it does not
        send null). Front-end code reading `department_name`/`live_status`
        must therefore handle `undefined`."""
        data = OsfaUserSerializer(make_user()).data

        assert "department_id" not in data
        assert "department_name" not in data
        assert "live_status" not in data
        assert data["live_status_record"] is None

    def test_flattens_live_status(self, make_user):
        status = OsfaLiveStatus.objects.create(status_text="At Desk", status_icon="bi-person")
        data = OsfaUserSerializer(make_user(live_status=status)).data

        assert data["live_status"] == "At Desk"
        assert data["live_status_record"] == {"id": status.pk, "status_text": "At Desk", "status_icon": "bi-person"}

    def test_never_exposes_password(self, make_user):
        assert "password" not in OsfaUserSerializer(make_user()).data
