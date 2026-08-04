from rest_framework import serializers
from .models import ExampleModel, OsfaRequests, OsfaUser, OsfaRequestUser, OsfaRequestsAttachments, OsfaLiveStatus

class ExampleModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExampleModel
        fields = '__all__'

class OsfaLiveStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = OsfaLiveStatus
        fields = ['id', 'status_text', 'status_icon']

class OsfaUserSerializer(serializers.ModelSerializer):
    department_id = serializers.IntegerField(source='department.id', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    live_status = serializers.CharField(source='live_status.status_text', read_only=True)
    live_status_record = OsfaLiveStatusSerializer(source='live_status', read_only=True)

    class Meta:
        model = OsfaUser
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'isRequestor',
            'isRequestorAdmin',
            'department_id',
            'department_name',
            'phone_number',
            'live_status',
            'live_status_record',
            'username',
        ]

class OsfaRequestsAttachmentsSerializer(serializers.ModelSerializer):
    class Meta:
        model = OsfaRequestsAttachments
        fields = ['id', 'original_name', 'file', 'uploaded_by', 'uploaded_at']

class OsfaRequestUserSerializer(serializers.ModelSerializer):
    user = OsfaUserSerializer(read_only=True)
    
    class Meta:
        model = OsfaRequestUser
        fields = ['id', 'user', 'request_signed']

class OsfaRequestsSerializer(serializers.ModelSerializer):
    requests_attachments = OsfaRequestsAttachmentsSerializer(many=True, read_only=True)
    osfarequestuser_set = OsfaRequestUserSerializer(many=True, read_only=True)
    
    class Meta:
        model = OsfaRequests
        fields = '__all__'