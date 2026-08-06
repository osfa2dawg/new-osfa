from django.urls import path
from . import views

urlpatterns = [
    #   SAVING SIGNATURE
    path('requests/signature/<int:pk>/<int:uid>', views.request_sign, name='request-sign'),
    
    #   DETAILS
    path('requests/<int:pk>', views.requests_detail, name='requests-details'),
    path('example/<int:pk>/', views.example_detail, name='example-detail'),    
    
    #   QUERIES
    path('users/<int:pk>', views.user_detail, name='user-detail'),
    path('users/by-department', views.users_by_department_list, name='users-by-department-list'),
    path('users/by-user-type', views.users_by_user_type_list, name='users-by-user-type-list'),
    path('users/requestors', views.user_requestors_list, name='users-requestors-list'),
    path('users/programmers', views.user_programmers_list, name='users-programmers-list'),
    
    #   LISTS
    path('example/', views.example_list, name='example-list'),
    path('requests/', views.requests_list, name='requests-list'),
    path('notaries/', views.notaries_list, name='notaries-list'),
]