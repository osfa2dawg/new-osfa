from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import ExampleModel, OsfaUser, OsfaDepartment

#    Extend UserAdmin
class OsfaUserAdmin(UserAdmin):
     list_display = ('first_name', 'last_name', 'username', 'department', 'isRequestor', 'isRequestorAdmin', 'isNotary', 'is_staff')
     list_filter = ('department', 'isRequestor', 'isRequestorAdmin', 'isNotary', 'is_staff')
     search_fields = ('username', 'email', 'first_name', 'last_name')
     fieldsets = (
          *UserAdmin.fieldsets,
          (
               'Custom Fields', {'fields': ('department', 'isRequestor', 'isRequestorAdmin','isRequestorProgrammer', 'isNotary', 'phone_number', 'birthday')}
          ),
     )
     
     add_fieldsets = (
          *UserAdmin.add_fieldsets,
          (
               'Custom Fields', {'fields': ('department', 'isRequestor', 'isRequestorAdmin', 'isRequestorProgrammer', 'isNotary', 'phone_number', 'birthday')}
          )
     )


#    Register your models here.
admin.site.register(ExampleModel)
admin.site.register(OsfaUser, OsfaUserAdmin)
admin.site.register(OsfaDepartment)