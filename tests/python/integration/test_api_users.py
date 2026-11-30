"""/api/users/* and /api/notaries/ — feed the live-status bar, employee
directory, notaries page and the requestor checkboxes on the request form."""
import pytest

from library.models import OsfaDepartment, OsfaLiveStatus, OsfaUserType

pytestmark = pytest.mark.integration


class TestByDepartment:
    def test_groups_users_sorted_with_unassigned_last(self, api, user, make_user):
        ops = OsfaDepartment.objects.create(name="Operations", code="OPS")
        eng = OsfaDepartment.objects.create(name="Engineering", code="ENG")
        OsfaDepartment.objects.create(name="Empty", code="EMP")
        zed = make_user(first_name="Zed", department=eng)
        amy = make_user(first_name="Amy", department=eng)
        bob = make_user(first_name="Bob", department=ops)

        payload = api.get("/api/users/by-department").json()

        assert [g["department_name"] for g in payload] == ["Engineering", "Operations", "Unassigned"]
        assert [u["id"] for u in payload[0]["users"]] == [amy.pk, zed.pk]
        assert [u["id"] for u in payload[1]["users"]] == [bob.pk]
        assert payload[2]["department_id"] is None
        assert user.pk in [u["id"] for u in payload[2]["users"]]

    def test_no_unassigned_group_when_everyone_has_a_department(self, api, user):
        user.department = OsfaDepartment.objects.create(name="Loans", code="LN")
        user.save()

        payload = api.get("/api/users/by-department").json()

        assert [g["department_name"] for g in payload] == ["Loans"]

    def test_includes_live_status(self, api, user):
        user.live_status = OsfaLiveStatus.objects.create(status_text="Active", status_icon="bi-check")
        user.save()

        me = api.get("/api/users/by-department").json()[0]["users"][0]

        assert me["live_status"] == "Active"
        assert me["live_status_record"]["status_icon"] == "bi-check"


class TestByUserType:
    def test_groups_by_type_with_minimal_fields(self, api, make_user):
        staff = OsfaUserType.objects.create(name="Staff")
        admin = OsfaUserType.objects.create(name="Admin")
        OsfaUserType.objects.create(name="Nobody")
        a = make_user(first_name="Alice", last_name="Adams", user_type=staff)
        b = make_user(first_name="Bob", last_name="Brown", user_type=admin)

        payload = api.get("/api/users/by-user-type").json()

        assert payload == [
            {"user_type": "Admin", "users": [{"id": b.pk, "first_name": "Bob", "last_name": "Brown"}]},
            {"user_type": "Staff", "users": [{"id": a.pk, "first_name": "Alice", "last_name": "Adams"}]},
        ]

    def test_users_without_type_are_not_listed(self, api, user):
        assert api.get("/api/users/by-user-type").json() == []


class TestRoleLists:
    @pytest.mark.parametrize("url,flag", [
        ("/api/users/requestors", "isRequestor"),
        ("/api/users/programmers", "isRequestorProgrammer"),
        ("/api/notaries/", "isNotary"),
    ])
    def test_only_flagged_users_sorted_by_first_name(self, api, make_user, url, flag):
        zoe = make_user(first_name="Zoe", **{flag: True})
        ann = make_user(first_name="Ann", **{flag: True})
        make_user(first_name="Not")

        payload = api.get(url).json()

        assert [u["id"] for u in payload] == [ann.pk, zoe.pk]


class TestUserDetail:
    def test_returns_user(self, api, make_user):
        u = make_user(username="ada", first_name="Ada", last_name="Lovelace", phone_number="555")
        payload = api.get(f"/api/users/{u.pk}").json()
        assert (payload["username"], payload["first_name"], payload["phone_number"]) == ("ada", "Ada", "555")

    def test_missing_user_is_404(self, api):
        assert api.get("/api/users/999999").status_code == 404
