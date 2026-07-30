from django.urls import path
from .views import home, login_view, logout_view, notaries, links

urlpatterns = [
    path('login/', login_view),
    path('logout/', logout_view),
    path('notaries/', notaries),
    path('links/', links),
    path('', home, name='home'),
]