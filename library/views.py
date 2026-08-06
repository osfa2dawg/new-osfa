from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime
from django.utils import timezone

from . import models
from . import serializers

from . import common


def _format_log_entry(user, changes):
     if user is None:
          user_name = 'SYSTEM'
     else:
          user_name = getattr(user, 'first_name', '') or getattr(user, 'username', '')
          user_name = user_name.upper() if user_name else 'SYSTEM'
     timestamp = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
     change_text = ', '.join(changes) if changes else 'no changes'
     return f"{user_name} [{timestamp}]: {change_text}"


def _append_request_log(request_obj, user, changes):
     entry = _format_log_entry(user, changes)
     existing_log = request_obj.log or ''
     request_obj.log = f"{existing_log}\n{entry}".strip() if existing_log else entry
     request_obj.save(update_fields=['log'])

# Create your views here.
@api_view(['GET', 'POST'])
def example_list(request):
     if request.method == 'GET':          
          data = models.ExampleModel.objects.all().order_by('-name')
          serializer = serializers.ExampleModelSerializer(data, many=True)
          return Response(serializer.data)
     
     elif request.method == 'POST':
          serializer = serializers.ExampleModelSerializer(data=request.data)
          
          if serializer.is_valid():
               serializer.save()
               return Response(serializer.data, status=status.HTTP_201_CREATED)
          
          return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'PATCH'])
def example_detail(request, pk):
     item = get_object_or_404(models.ExampleModel, pk=pk)
     
     if request.method == 'GET':          
          serializer = serializers.ExampleModelSerializer(item)
          return Response(serializer.data)
     
     elif request.method in ['PUT', 'PATCH']:
          partial = (request.method == 'PATCH')
          serializer = serializers.ExampleModelSerializer(item, data=request.data, partial=partial)
          
          if serializer.is_valid():
               serializer.save()
               return Response(serializer.data)
          
          return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
     
@api_view(['GET', 'POST'])
def requests_list(request):
     if request.method == 'GET':
          data = models.OsfaRequests.objects.all().order_by('-request_date')
          serializer = serializers.OsfaRequestsSerializer(data, many=True)
          return Response(serializer.data)
     elif request.method == 'POST':
          deadline_value = request.data.get('deadline') or request.data.get('deadline_select')
          request_date_value = request.data.get('request_date')          
          delete_date_value = common.nullable_date(request.data.get('delete_date'))

          complete_date_value = None
          if request.data.get('status') == "C":
               complete_date_value = datetime.now().strftime("%Y-%m-%d")

          payload = {
               'number': request.data.get('number'),
               'request_date': datetime.strptime(request_date_value, '%Y-%m-%d').date() if request_date_value else None,
               'subject': request.data.get('subject'),
               'status': request.data.get('status') or 'P',
               'priority': request.data.get('priority'),
               'source': request.data.get('source'),
               'program': request.data.get('program'),
               'department': request.data.get('department'),
               'deadline': deadline_value,
               'comment': request.data.get('comment'),
               'complete_date': complete_date_value,
               'delete_date': delete_date_value,
          }

          serializer = serializers.OsfaRequestsSerializer(data=payload)

          if serializer.is_valid():
               request_obj = serializer.save()

               requesting_user_ids = common.parse_ids(request.data.get('requesting_user_ids'))
               programmer_ids = common.parse_ids(request.data.get('programmer_ids'))
               linked_ids = set(requesting_user_ids + programmer_ids)

               #    ADD REQUESTORS
               for user_id in linked_ids:
                    models.OsfaRequestUser.objects.get_or_create(
                         user_id=user_id,
                         request=request_obj
                    )

               #    ADD REQUESTOR ADMINS
               requestor_admins = models.OsfaUser.objects.filter(isRequestorAdmin=1)
               for admin in requestor_admins:
                    models.OsfaRequestUser.objects.get_or_create(
                         user_id=admin.pk,
                         request=request_obj
                    )

               #    ADD UPLOADED FILES
               for uploaded_file in request.FILES.getlist('attachments'):
                    models.OsfaRequestsAttachments.objects.create(
                         request=request_obj,
                         uploaded_by=request.user if request.user.is_authenticated else None,
                         original_name=uploaded_file.name,
                         file=uploaded_file
                    )

               if request.user.is_authenticated:
                    _append_request_log(request_obj, request.user, ['created request'])

               return Response(serializer.data, status=status.HTTP_201_CREATED)

          return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PATCH', 'DELETE'])
def requests_detail(request, pk):
     item = get_object_or_404(
          models.OsfaRequests.objects.prefetch_related(
               'requests_attachments',
               'osfarequestuser_set__user'
          ),
          pk=pk
     )
     
     if request.method == 'GET':
          serializer = serializers.OsfaRequestsSerializer(item)
          return Response(serializer.data)
     
     if request.method == 'DELETE':
          item.delete()
          return Response(status=status.HTTP_204_NO_CONTENT)

     if request.method == 'PATCH':
          complete_date_value = None
          if request.data.get('status') == "C" and request.data.get('complete_date') == 'null':
               complete_date_value = datetime.now().strftime("%Y-%m-%d")
          
          original_values = {
               'subject': item.subject,
               'status': item.status,
               'priority': item.priority,
               'source': item.source,
               'program': item.program,
               'department': item.department,
               'deadline': item.deadline,
               'comment': item.comment,
               'delete_date': item.delete_date,
          }

          partial = True
          payload = {
               'number': request.data.get('number', item.number),
               'request_date': request.data.get('request_date', item.request_date),
               'subject': request.data.get('subject', item.subject),
               'status': request.data.get('status', item.status),
               'priority': request.data.get('priority', item.priority),
               'source': request.data.get('source', item.source),
               'program': request.data.get('program', item.program),
               'department': request.data.get('department', item.department),
               'deadline': request.data.get('deadline', item.deadline),
               'comment': request.data.get('comment', item.comment),
               'complete_date': complete_date_value,
               'delete_date': common.nullable_date(request.data.get('delete_date', item.delete_date)),
          }

          if request.data.get('request_date') is None and 'request_date' not in request.data:
               payload['request_date'] = item.request_date

          serializer = serializers.OsfaRequestsSerializer(item, data=payload, partial=partial)

          if serializer.is_valid():
               request_obj = serializer.save()

               requesting_user_ids = common.parse_ids(request.data.get('requesting_user_ids'))
               programmer_ids = common.parse_ids(request.data.get('programmer_ids'))
               linked_ids = set(requesting_user_ids + programmer_ids)

               existing_user_ids = set(models.OsfaRequestUser.objects.filter(request=request_obj).values_list('user_id', flat=True))

               for user_id in linked_ids:
                    models.OsfaRequestUser.objects.get_or_create(
                         user_id=user_id,
                         request=request_obj
                    )

               for user_id in existing_user_ids - linked_ids:
                    models.OsfaRequestUser.objects.filter(request=request_obj, user_id=user_id).delete()

               requestor_admins = models.OsfaUser.objects.filter(isRequestorAdmin=1)
               for admin in requestor_admins:
                    models.OsfaRequestUser.objects.get_or_create(
                         user_id=admin.pk,
                         request=request_obj
                    )

               added_user_ids = []
               if request.data.get('requesting_user_ids') is not None:
                    added_user_ids = [user_id for user_id in linked_ids if user_id not in existing_user_ids]
               remove_attachment_ids = common.parse_ids(request.data.get('remove_attachment_ids'))
               if remove_attachment_ids:
                    models.OsfaRequestsAttachments.objects.filter(
                         request=request_obj,
                         pk__in=remove_attachment_ids
                    ).delete()

               change_fields = []
               if request.data.get('subject') is not None and request.data.get('subject') != original_values['subject']:
                    change_fields.append(f"subject: {request.data.get('subject')}")
               if request.data.get('status') is not None and request.data.get('status') != original_values['status']:
                    change_fields.append(f"status: {request.data.get('status')}")
               if request.data.get('priority') is not None and request.data.get('priority') != original_values['priority']:
                    change_fields.append(f"priority: {request.data.get('priority')}")
               if request.data.get('source') is not None and request.data.get('source') != original_values['source']:
                    change_fields.append(f"source: {request.data.get('source')}")
               if request.data.get('department') is not None and request.data.get('department') != original_values['department']:
                    change_fields.append(f"department: {request.data.get('department')}")
               if request.data.get('program') is not None and request.data.get('program') != original_values['program']:
                    change_fields.append(f"program: {request.data.get('program')}")
               if request.data.get('deadline') is not None and request.data.get('deadline') != original_values['deadline']:
                    change_fields.append(f"deadline: {request.data.get('deadline')}")
               if request.data.get('comment') is not None and request.data.get('comment') != original_values['comment']:
                    change_fields.append(f"comment: {request.data.get('comment')}")
               if request.data.get('delete_date') is not None and common.nullable_date(request.data.get('delete_date')) != original_values['delete_date']:
                    change_fields.append(f"delete_date: {request.data.get('delete_date')}")

               if added_user_ids:
                    change_fields.append(f"users added: {', '.join(str(user_id) for user_id in added_user_ids)}")
               if remove_attachment_ids:
                    change_fields.append(f"attachments removed: {', '.join(str(item) for item in remove_attachment_ids)}")

               if 'attachments' in request.FILES:
                    change_fields.append('attachments added')

               if change_fields:
                    _append_request_log(request_obj, request.user if request.user.is_authenticated else None, change_fields)

               if 'attachments' in request.FILES:
                    for uploaded_file in request.FILES.getlist('attachments'):
                         models.OsfaRequestsAttachments.objects.create(
                              request=request_obj,
                              uploaded_by=request.user if request.user.is_authenticated else None,
                              original_name=uploaded_file.name,
                              file=uploaded_file
                         )

               return Response(serializers.OsfaRequestsSerializer(request_obj).data)

          return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
     
     return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)
     
@api_view(['GET'])
def user_detail(request, pk):
     user = get_object_or_404(models.OsfaUser, pk=pk)
     serializer = serializers.OsfaUserSerializer(user)
     return Response(serializer.data)

@api_view(['GET'])
def users_by_department_list(request):
     grouped_users = []

     departments = models.OsfaDepartment.objects.all().order_by('name')
     for department in departments:
          users = models.OsfaUser.objects.filter(department=department).order_by('first_name', 'last_name', 'username')
          if not users.exists():
               continue

          grouped_users.append({
               'department_id': getattr(department, 'pk', None),
               'department_name': department.name,
               'users': serializers.OsfaUserSerializer(users, many=True).data,
          })

     unassigned_users = models.OsfaUser.objects.filter(department__isnull=True).order_by('first_name', 'last_name', 'username')
     if unassigned_users.exists():
          grouped_users.append({
               'department_id': None,
               'department_name': 'Unassigned',
               'users': serializers.OsfaUserSerializer(unassigned_users, many=True).data,
          })

     return Response(grouped_users)

@api_view(['GET'])
def users_by_user_type_list(request):
     grouped_users = []

     user_types = models.OsfaUserType.objects.all().order_by('name')
     for user_type in user_types:
          users = models.OsfaUser.objects.filter(user_type=user_type).order_by('first_name', 'last_name', 'username')
          if not users.exists():
               continue

          payload = [
               {
                    'id': user.pk,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
               }
               for user in users
          ]

          grouped_users.append({
               'user_type': user_type.name,
               'users': payload,
          })

     return Response(grouped_users)

@api_view(['GET'])
def user_requestors_list(request):
     data = models.OsfaUser.objects.filter(isRequestor=1).order_by('first_name')
     serializer = serializers.OsfaUserSerializer(data, many=True)
     return Response(serializer.data)

@api_view(['GET'])
def user_programmers_list(request):
     data = models.OsfaUser.objects.filter(isRequestorProgrammer=1).order_by('first_name')
     serializer = serializers.OsfaUserSerializer(data, many=True)
     return Response(serializer.data)

@api_view(['POST'])
def request_sign(request, pk, uid):
     request_user = get_object_or_404(
          models.OsfaRequestUser,
          request_id=pk,
          user_id=uid
     )

     request_user.request_signed = datetime.now()
     request_user.save(update_fields=['request_signed'])

     timestamp = request_user.request_signed
     signed_at = timestamp.isoformat() if timestamp is not None else None
     return Response({'status': 'ok', 'request_signed': signed_at})

@api_view(['GET'])
def notaries_list(request):
     data = models.OsfaUser.objects.filter(isNotary=1).order_by('first_name')
     serializer = serializers.OsfaUserSerializer(data, many=True)
     return Response(serializer.data)
