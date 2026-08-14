from django.urls import path
from .views import handbook_home, handbook_page

urlpatterns = [
     path("", handbook_home, name="handbook_home"),
     path("<slug:slug>/", handbook_page, name="handbook_page"),    
]