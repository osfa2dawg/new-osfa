import json

from django.test import TestCase
from rest_framework.test import APIClient

from .models import OsfaDepartment, OsfaRequestUser, OsfaRequests, OsfaUser, OsfaRequestsAttachments, OsfaLiveStatus, OsfaUserType

#   python manage.py test library.tests


class RequestPatchTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='patcher', password='secret123')
        self.client.force_authenticate(user=self.user)
        self.request_obj = OsfaRequests.objects.create(
            number=2,
            request_date='2024-01-02',
            subject='Original subject',
            status='P',
            complete_date='2026-01-01',
        )

    def test_patch_updates_existing_request(self):
        response = self.client.patch(
            f'/api/requests/{self.request_obj.pk}',
            {'subject': 'Updated subject', 'status': 'C'},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.subject, 'Updated subject')
        self.assertEqual(self.request_obj.status, 'C')

    def test_patch_appends_log_entry(self):
        existing_user = OsfaUser.objects.create_user(username='existing-user', password='secret123')
        new_user = OsfaUser.objects.create_user(username='new-user', password='secret123')
        attachment = OsfaRequestsAttachments.objects.create(
            request=self.request_obj,
            uploaded_by=self.user,
            original_name='old-file.txt',
            file='uploads/old-file.txt',
        )

        response = self.client.patch(
            f'/api/requests/{self.request_obj.pk}',
            {
                'subject': 'Updated subject',
                'status': 'C',
                'requesting_user_ids': json.dumps([str(existing_user.pk), str(new_user.pk)]),
                'remove_attachment_ids': [attachment.pk],
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.request_obj.refresh_from_db()
        log_text = self.request_obj.log or ""
        self.assertIn('PATCHER', log_text.upper())
        self.assertIn('subject', log_text.lower())
        self.assertIn('updated subject', log_text.lower())
        self.assertIn('users added', log_text.lower())
        self.assertIn('attachments removed', log_text.lower())

    def test_patch_preserves_existing_request_users_when_ids_are_sent(self):
        existing_user = OsfaUser.objects.create_user(username='existing-user', password='secret123')
        new_user = OsfaUser.objects.create_user(username='new-user', password='secret123')
        OsfaRequestUser.objects.create(user=existing_user, request=self.request_obj)

        response = self.client.patch(
            f'/api/requests/{self.request_obj.pk}',
            {
                'subject': 'Updated subject',
                'status': 'P',
                'requesting_user_ids': json.dumps([str(existing_user.pk), str(new_user.pk)]),
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        linked_user_ids = set(
            OsfaRequestUser.objects.filter(request=self.request_obj).values_list('user_id', flat=True)
        )
        self.assertIn(existing_user.pk, linked_user_ids)
        self.assertIn(new_user.pk, linked_user_ids)


class RequestAttachmentRemovalTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='attachment-user', password='secret123')
        self.client.force_authenticate(user=self.user)
        self.request_obj = OsfaRequests.objects.create(
            number=3,
            request_date='2024-01-03',
            subject='Attachment request',
            status='P',
        )
        self.attachment = OsfaRequestsAttachments.objects.create(
            request=self.request_obj,
            uploaded_by=self.user,
            original_name='old-file.txt',
            file='uploads/old-file.txt',
        )

    def test_patch_removes_selected_existing_attachments(self):
        response = self.client.patch(
            f'/api/requests/{self.request_obj.pk}',
            {'subject': 'Attachment request', 'remove_attachment_ids': [self.attachment.pk]},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(OsfaRequestsAttachments.objects.filter(pk=self.attachment.pk).exists())


class RequestDeleteTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='delete-user', password='secret123')
        self.client.force_authenticate(user=self.user)
        self.request_obj = OsfaRequests.objects.create(
            number=4,
            request_date='2024-01-04',
            subject='Delete me',
            status='P',
        )

    def test_delete_request_removes_it(self):
        response = self.client.delete(f'/api/requests/{self.request_obj.pk}')

        self.assertEqual(response.status_code, 204)
        self.assertFalse(OsfaRequests.objects.filter(pk=self.request_obj.pk).exists())


class UserDepartmentGroupingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='group-viewer', password='secret123')
        self.client.force_authenticate(user=self.user)

        self.department_a = OsfaDepartment.objects.create(name='Engineering', code='ENG')
        self.department_b = OsfaDepartment.objects.create(name='Operations', code='OPS')

        self.user_a = OsfaUser.objects.create_user(username='alice', password='secret123', department=self.department_a)
        self.user_b = OsfaUser.objects.create_user(username='bob', password='secret123', department=self.department_b)
        self.user_c = OsfaUser.objects.create_user(username='carol', password='secret123')

    def test_groups_users_by_department(self):
        response = self.client.get('/api/users/by-department')

        self.assertEqual(response.status_code, 200)
        payload = response.json()

        self.assertEqual(len(payload), 3)

        grouped = {item['department_name']: item['users'] for item in payload}
        self.assertIn('Engineering', grouped)
        self.assertIn('Operations', grouped)
        self.assertIn('Unassigned', grouped)

        self.assertIn(self.user_a.pk, [user['id'] for user in grouped['Engineering']])
        self.assertIn(self.user_b.pk, [user['id'] for user in grouped['Operations']])
        self.assertIn(self.user_c.pk, [user['id'] for user in grouped['Unassigned']])


class UserLiveStatusTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='livestatus-user', password='secret123')
        self.live_status = OsfaLiveStatus.objects.create(status_text='Active', status_icon='✅')
        self.user.live_status = self.live_status
        self.user.save(update_fields=['live_status'])
        self.client.force_authenticate(user=self.user)

    def test_includes_live_status_and_live_status_record_in_user_payload(self):
        response = self.client.get('/api/users/by-department')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        flat_users = [user for group in payload for user in group['users']]
        user_payload = next(user for user in flat_users if user['id'] == self.user.pk)

        self.assertEqual(user_payload['live_status'], 'Active')
        self.assertEqual(user_payload['live_status_record']['status_text'], 'Active')
        self.assertEqual(user_payload['live_status_record']['status_icon'], '✅')


class UserDetailTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(
            username='detail-user',
            password='secret123',
            first_name='Ada',
            last_name='Lovelace',
        )
        self.client.force_authenticate(user=self.user)

    def test_returns_full_user_record_by_id(self):
        response = self.client.get(f'/api/users/{self.user.pk}')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['id'], self.user.pk)
        self.assertEqual(payload['username'], 'detail-user')
        self.assertEqual(payload['first_name'], 'Ada')
        self.assertEqual(payload['last_name'], 'Lovelace')


class UserTypeGroupingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='type-viewer', password='secret123')
        self.client.force_authenticate(user=self.user)

        self.requestor_type = OsfaUserType.objects.create(name='Requestor')
        self.programmer_type = OsfaUserType.objects.create(name='Programmer')
        self.notary_type = OsfaUserType.objects.create(name='Notary')

        self.requestor = OsfaUser.objects.create_user(
            username='requestor-user',
            password='secret123',
            first_name='Alice',
            last_name='Adams',
            user_type=self.requestor_type,
        )
        self.programmer = OsfaUser.objects.create_user(
            username='programmer-user',
            password='secret123',
            first_name='Bob',
            last_name='Brown',
            user_type=self.programmer_type,
        )
        self.notary = OsfaUser.objects.create_user(
            username='notary-user',
            password='secret123',
            first_name='Carol',
            last_name='Clark',
            user_type=self.notary_type,
        )

    def test_groups_users_by_user_type_with_first_and_last_names(self):
        response = self.client.get('/api/users/by-user-type')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        grouped = {item['user_type']: item['users'] for item in payload}

        self.assertIn('Requestor', grouped)
        self.assertIn('Programmer', grouped)
        self.assertIn('Notary', grouped)

        requestor_user = next(user for user in grouped['Requestor'] if user['first_name'] == 'Alice')
        programmer_user = next(user for user in grouped['Programmer'] if user['first_name'] == 'Bob')
        notary_user = next(user for user in grouped['Notary'] if user['first_name'] == 'Carol')

        self.assertEqual(requestor_user['last_name'], 'Adams')
        self.assertEqual(programmer_user['last_name'], 'Brown')
        self.assertEqual(notary_user['last_name'], 'Clark')


class RequestSignTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = OsfaUser.objects.create_user(username='tester', password='secret123')
        self.client.force_authenticate(user=self.user)
        self.request_obj = OsfaRequests.objects.create(
            number=1,
            request_date='2024-01-01',
            subject='Test request',
            status='P',
        )
        self.request_user = OsfaRequestUser.objects.create(
            user=self.user,
            request=self.request_obj,
        )

    def test_request_sign_marks_user_as_signed(self):
        response = self.client.post(f'/api/requests/signature/{self.request_obj.pk}/{self.user.pk}')

        self.assertEqual(response.status_code, 200)
        self.request_user.refresh_from_db()
        self.assertIsNotNone(self.request_user.request_signed)
