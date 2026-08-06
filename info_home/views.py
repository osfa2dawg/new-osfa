from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.db.models import Prefetch
from library.models import OsfaLinksCategory, OsfaLinks

# Create your views here.
def login_view(request):
     if request.method == 'POST':
          username = request.POST.get('username')
          password = request.POST.get('password')
          
          user = authenticate(request, username=username, password=password)
          
          if user is not None:
               login(request=request, user=user)
               return redirect('/')
          else:
               return render(request, 'registration/login.html', {'error': 'Invalid Credentials'})

     return render(request, 'registration/login.html')

def logout_view(request):
     logout(request)
     return redirect('/login/')

@login_required
def home(request):
    return render(request, 'info_home/home.html')

@login_required
def notaries(request):
     return render(request, 'info_home/notaries.html')

@login_required
def links(request):
     categories = OsfaLinksCategory.objects.prefetch_related(
          Prefetch('links', queryset=OsfaLinks.objects.order_by('link_text'))
     ).order_by('category')
     return render(request, 'info_home/links.html', {'categories': categories})

@login_required
def employee_directory(request):
     return render(request, 'info_home/employee_directory.html')