from rest_framework import serializers
from .models import ExampleModel, OsfaRequests, OsfaUser, OsfaRequestUser, OsfaRequestsAttachments

class ExampleModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExampleModel
        fields = '__all__'

class OsfaUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = OsfaUser
        fields = ['id', 'email', 'first_name', 'last_name', 'isRequestor', 'isRequestorAdmin']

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