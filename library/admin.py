from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import ExampleModel, OsfaUser, OsfaDepartment, OsfaLinks, OsfaLinksCategory, OsfaLiveStatus, OsfaUserType

#    Extend UserAdmin
class OsfaUserAdmin(UserAdmin):
     list_display = ('first_name', 'last_name', 'username', 'department', 'live_status', 'isRequestor', 'isRequestorAdmin', 'isNotary', 'is_staff', 'user_type')
     list_filter = ('department', 'live_status', 'isRequestor', 'isRequestorAdmin', 'isNotary', 'is_staff', 'user_type')
     search_fields = ('username', 'email', 'first_name', 'last_name', 'user_type')
     fieldsets = (
          *UserAdmin.fieldsets,
          (
               'Custom Fields', {'fields': ('department', 'live_status', 'isRequestor', 'isRequestorAdmin','isRequestorProgrammer', 'isNotary', 'phone_number', 'birthday', 'user_type')}
          ),
     )
     
     add_fieldsets = (
          *UserAdmin.add_fieldsets,
          (
               'Custom Fields', {'fields': ('department', 'isRequestor', 'isRequestorAdmin', 'isRequestorProgrammer', 'isNotary', 'phone_number', 'birthday', 'user_type')}
          )
     )


#    Register your models here.
admin.site.register(ExampleModel)
admin.site.register(OsfaUser, OsfaUserAdmin)
admin.site.register(OsfaDepartment)
admin.site.register(OsfaLiveStatus)
class OsfaLinksAdmin(admin.ModelAdmin):
     list_display = ('link_text', 'category', 'link_url')
     list_filter = ('category',)
     search_fields = ('link_text', 'link_url')

admin.site.register(OsfaLinks, OsfaLinksAdmin)
admin.site.register(OsfaLinksCategory)
admin.site.register(OsfaUserType)