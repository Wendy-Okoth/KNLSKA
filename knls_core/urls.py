"""
URL configuration for knls_core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from library import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),  # The new public landing page
    path('explore/', views.explore_books, name='explore'),
    path('membership/pay/', views.membership_payment, name='membership-pay'),
    path('accounts/', include('django.contrib.auth.urls')), 
    path('signup/', views.signup, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('scan/', views.scan_page, name='scan'),
    path('verify-book/', views.verify_book, name='verify-book'),
    path('dashboard/', views.reader_dashboard, name='reader-dashboard'),
    path('mpesa/callback/', views.mpesa_callback, name='mpesa-callback'),
    path('borrow-book/<int:book_id>/', views.borrow_book, name='borrow-book'),
]
