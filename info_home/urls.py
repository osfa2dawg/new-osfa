from django.urls import path, include
from .views import home, login_view, logout_view, notaries, links, employee_directory

from wagtail.admin import urls as wagtailadmin_urls
from wagtail import urls as wagtail_urls

urlpatterns = [
    path('login/', login_view),
    path('logout/', logout_view),
    path('notaries/', notaries),
    path('links/', links),
    path('employee-directory/', employee_directory),
    path('handbook/', include(wagtail_urls)),
    path('', home, name='home'),
]