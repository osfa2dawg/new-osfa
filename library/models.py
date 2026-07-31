from django.contrib.auth.models import AbstractUser
from django.db import models

# Create your models here.


def osfa_attachment_upload_path(instance, filename):
     """
     Generate a dynamic upload path for request attachments.
     Organizes files as: osfa_requests/REQUEST_NUMBER/filename
     """
     request_number = instance.request.number
     return f"osfa_requests/{request_number}/{filename}"

class ExampleModel(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()

    def __str__(self):
        return self.name
       
class OsfaDepartment(models.Model):
    name = models.CharField(max_length=255, blank=False, null=False)
    code = models.CharField(max_length=5, blank=False, null=False)
    description = models.CharField(max_length=255, blank=True, null=True)
    
    def __str__(self):
        return self.name            
    
    
class OsfaRequestUser(models.Model):
    user = models.ForeignKey("OsfaUser", on_delete=models.CASCADE)
    request = models.ForeignKey("OsfaRequests", on_delete=models.CASCADE)
    request_signed = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ('user', 'request')
class OsfaLiveStatus(models.Model):
    status_text = models.CharField(max_length=50, null=False)
    status_icon = models.CharField(max_length=50, null=False)

    def __str__(self):
        return self.status_text

class OsfaUser(AbstractUser):
    extra_field = models.CharField(max_length=100, blank=True)
    department = models.ForeignKey(OsfaDepartment, on_delete=models.CASCADE, null=True, blank=True, related_name="users", verbose_name='Department')  
    live_status = models.ForeignKey(
        OsfaLiveStatus,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name='Live Status'
    )
    isRequestor = models.BooleanField(null=False, default=False, verbose_name='Is Requestor')
    isRequestorAdmin = models.BooleanField(null=False, default=False, verbose_name='Is Requestor Admin')
    isRequestorProgrammer = models.BooleanField(null=False, default=False, verbose_name='Is Requestor Programmer')
    isNotary = models.BooleanField(null=False, default=False, verbose_name="Is Notary")
    phone_number = models.CharField(max_length=20, blank=True)
    birthday = models.CharField(max_length=5, blank=True)
     
class OsfaRequests(models.Model):
    number = models.IntegerField(unique=True, null=False)
    request_date = models.DateField(null=False)
    subject = models.CharField(max_length=256, null=False)
    status = models.CharField(max_length=32, null=True, blank=True)
    priority = models.CharField(max_length=32, null=True, blank=True)
    source = models.CharField(max_length=32, null=True, blank=True)
    program = models.CharField(max_length=128, null=True, blank=True)
    department = models.CharField(max_length=32, null=True, blank=True)
    deadline = models.CharField(max_length=32, null=True, blank=True)
    comment = models.TextField(null=True, blank=True)
    complete_date = models.DateField(null=True, blank=True)
    delete_date = models.DateTimeField(null=True, blank=True)
    approved = models.BooleanField(default=False)
    log = models.TextField(null=True, blank=True)
    
    users = models.ManyToManyField(
        OsfaUser,
        through='OsfaRequestUser',
        related_name='requests'
    )

class OsfaRequestsAttachments(models.Model):
    request = models.ForeignKey(
        OsfaRequests,
        on_delete=models.CASCADE,
        related_name='requests_attachments'
    )
    uploaded_by = models.ForeignKey(
        OsfaUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    original_name = models.CharField(max_length=255)
    file = models.FileField(upload_to=osfa_attachment_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
class OsfaLinksCategory(models.Model):
    category = models.CharField(max_length=255, null=False)

    def __str__(self):
        return self.category

class OsfaLinks(models.Model):
    link_text = models.CharField(max_length=255, null=False)
    link_url = models.CharField(max_length=255, null=False)
    category = models.ForeignKey(
        OsfaLinksCategory,
        on_delete=models.CASCADE,
        related_name='links',
        null=True,
        blank=True,
    )

    def __str__(self):
        return self.link_text
    

    