import json

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime

from . import models
from . import serializers

from . import common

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
          payload = {
               'number': request.data.get('number'),
               'request_date': datetime.strptime(request.data.get('request_date'), '%Y-%m-%d').date(),
               'subject': request.data.get('subject'),
               'status': request.data.get('status') or 'P',
               'priority': request.data.get('priority'),
               'source': request.data.get('source'),
               'program': request.data.get('program'),
               'department': request.data.get('department'),
               'deadline': deadline_value,
               'comment': request.data.get('comment'),
               'complete_date': common.nullable_date(request.data.get('complete_date')),
               'delete_date': common.nullable_date(request.data.get('delete_date')),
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

               return Response(serializer.data, status=status.HTTP_201_CREATED)

          return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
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
     
     return
     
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
