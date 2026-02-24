from django.shortcuts import render, redirect
from datetime import timedelta
from django.utils import timezone
from .models import Book
from django.contrib.auth.decorators import login_required
from .models import Membership
from datetime import timedelta
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.http import JsonResponse
import json

def calculate_expiry(tier):
    now = timezone.now()
    if tier == 'DAILY':
        return now + timedelta(days=1)
    elif tier == 'WEEKLY':
        return now + timedelta(weeks=1)
    elif tier == 'MONTHLY':
        return now + timedelta(days=30)
    elif tier == 'BI-ANNUAL':
        return now + timedelta(days=182) 
    elif tier == 'YEARLY':
        return now + timedelta(days=365)
    return now

@login_required
def membership_payment(request):
    if request.method == "POST":
        tier = request.POST.get('tier')
        # Logic to calculate expiry based on choice
        days = {
            'DAILY': 1,
            'WEEKLY': 7,
            'MONTHLY': 30,
            'BI-ANNUAL': 182,
            'YEARLY': 365
        }
        
        # Get or create membership for user
        member, created = Membership.objects.get_or_create(
            user=request.user,
            defaults={'expiry_date': timezone.now()}
        )
        
        member.membership_type = tier
        member.expiry_date = timezone.now() + timedelta(days=days[tier])
        member.is_active = True
        member.save()
        
        return redirect('explore')

    return render(request, 'membership_pay.html')

def home(request):
    return render(request, 'home.html')

@login_required # This protects the page!
def explore_books(request):
    books = Book.objects.all()
    return render(request, 'explore.html', {'books': books})

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('explore')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})


@login_required
def scan_page(request):
    return render(request, 'scan.html')

@login_required
def verify_book(request):
    if request.method == "POST":
        data = json.loads(request.body)
        scanned_id = data.get('unique_tag')
        
        try:
            book = Book.objects.get(unique_tag=scanned_id)
            return JsonResponse({
                'status': 'success',
                'title': book.title,
                'author': book.author,
                'message': '✅ GENUINE KNLS KA COPY'
            })
        except Book.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': '🚨 COUNTERFEIT ALERT: This tag is not registered!'
            }, status=404)