import json
import base64
import requests
from datetime import datetime, timedelta
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from requests.auth import HTTPBasicAuth
from decouple import config
import uuid
from .models import Book, Membership, Loan
from django.core.exceptions import ValidationError

# --- HELPER: GET MPESA TOKEN ---
def get_mpesa_token():
    consumer_key = config('MPESA_CONSUMER_KEY')
    consumer_secret = config('MPESA_CONSUMER_SECRET')
    api_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    
    try:
        r = requests.get(api_URL, auth=HTTPBasicAuth(consumer_key, consumer_secret))
        return r.json().get('access_token')
    except Exception:
        return None

# --- HELPER: TRIGGER STK PUSH ---
def trigger_stk_push(access_token, phone, amount):
    url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    headers = {"Authorization": f"Bearer {access_token}"}
    
    business_short_code = "174379"
    passkey = config('MPESA_PASSKEY')
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    
    password_str = business_short_code + passkey + timestamp
    password = base64.b64encode(password_str.encode()).decode()

    payload = {
        "BusinessShortCode": business_short_code,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone,
        "PartyB": business_short_code,
        "PhoneNumber": phone,
        "CallBackURL": "https://your-ngrok-url.ngrok-free.app/mpesa/callback/", 
        "AccountReference": "KasaraniLibrary",
        "TransactionDesc": "Membership Payment"
    }

    response = requests.post(url, json=payload, headers=headers)
    return response.json()

# --- VIEWS ---

def home(request):
    return render(request, 'home.html')

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('reader-dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})

@login_required
def reader_dashboard(request):
    books = Book.objects.all().order_by('-id')
    membership = Membership.objects.filter(user=request.user).first()
    
    status = "PENDING"
    days_left = 0
    
    if membership and membership.is_active:
        if membership.expiry_date > timezone.now():
            status = "ACTIVE"
            delta = membership.expiry_date - timezone.now()
            days_left = delta.days + (1 if delta.seconds > 0 else 0)
        else:
            membership.is_active = False
            membership.save()
            status = "EXPIRED"

    return render(request, 'reader_dashboard.html', {
        'books': books, 
        'status': status, 
        'days_left': days_left
    })

@login_required
def membership_payment(request):
    if request.method == "POST":
        tier = request.POST.get('tier')
        phone = request.POST.get('phone_number')
        
        price_map = {'DAILY': 20, 'WEEKLY': 50, 'MONTHLY': 150, 'BI-ANNUAL': 600, 'YEARLY': 1000}
        days_map = {'DAILY': 1, 'WEEKLY': 7, 'MONTHLY': 30, 'BI-ANNUAL': 182, 'YEARLY': 365}
        
        amount = price_map.get(tier, 20)
        token = get_mpesa_token()
        
        if token:
            stk_response = trigger_stk_push(token, phone, amount)
            
            if stk_response.get('ResponseCode') == '0':
                # For testing: activate immediately. 
                # In production, move this logic to mpesa_callback
                member, created = Membership.objects.update_or_create(
                    user=request.user,
                    defaults={
                        'membership_type': tier,
                        'expiry_date': timezone.now() + timedelta(days=days_map.get(tier, 1)),
                        'is_active': True
                    }
                )
                return redirect('reader-dashboard')
        
        return JsonResponse({"error": "Payment initialization failed"}, status=400)

    return render(request, 'membership_pay.html')

@csrf_exempt
def mpesa_callback(request):
    # This receives the data from Safaricom after the user enters their PIN
    data = json.loads(request.body)
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Success"})

@login_required
def explore_books(request):
    books = Book.objects.all()
    return render(request, 'explore.html', {'books': books})

@login_required
def scan_page(request):
    return render(request, 'scan.html')

@login_required
def verify_book(request):
    if request.method == "POST":
        # 1. Membership Guard
        membership = Membership.objects.filter(user=request.user).first()
        if not membership or not membership.is_active or membership.expiry_date < timezone.now():
            return JsonResponse({
                'status': 'error', 
                'message': '🚨 Access Denied: Please activate your membership to verify books.'
            }, status=403)

        try:
            data = json.loads(request.body)
            scanned_id = data.get('unique_tag')
            
            # 2. Find Book
            book = Book.objects.get(unique_tag=scanned_id)
            
            # Check if it's already borrowed by someone else
            availability_msg = '✅ GENUINE KNLS KASARANI COPY' if book.is_available else '⚠️ GENUINE BUT CURRENTLY BORROWED'

            return JsonResponse({
                'status': 'success',
                'book_id': book.id,  # Crucial for the borrow button
                'title': book.title.upper(),
                'author': book.author,
                'is_available': book.is_available,
                'message': availability_msg
            })
            
        except (Book.DoesNotExist, ValueError, ValidationError):
            return JsonResponse({
                'status': 'error', 
                'message': '🚨 COUNTERFEIT ALERT: This tag is not registered!'
            }, status=404)

@login_required
def borrow_book(request, book_id):
    if request.method == "POST":
        try:
            book = Book.objects.get(id=book_id)
            
            if not book.is_available:
                return JsonResponse({'status': 'error', 'message': 'This book is already taken!'})

            # Create the Loan record
            Loan.objects.create(
                user=request.user,
                book=book,
                due_date=timezone.now() + timedelta(days=14), # 2 weeks
                fine_amount=0.00
            )

            # Mark as unavailable
            book.is_available = False
            book.save()

            return JsonResponse({'status': 'success', 'message': f'Successfully borrowed {book.title}!'})
        except Book.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Book not found.'})
    if request.method == "POST":
        # 1. Check Membership Status first
        membership = Membership.objects.filter(user=request.user).first()
        if not membership or not membership.is_active or membership.expiry_date < timezone.now():
            return JsonResponse({
                'status': 'error', 
                'message': '🚨 Access Denied: Please activate your membership to verify books.'
            }, status=403)

        try:
            data = json.loads(request.body)
            scanned_id = data.get('unique_tag')
            
            # 2. Try to find the book using the scanned string
            # UUIDField is smart enough to handle the string-to-UUID conversion usually,
            # but wrapping it in Book.objects.get(unique_tag=scanned_id) is the standard way.
            book = Book.objects.get(unique_tag=scanned_id)
            
            return JsonResponse({
                'status': 'success',
                'title': book.title.upper(),
                'author': book.author,
                'message': '✅ GENUINE KNLS KASARANI COPY'
            })
            
        except (Book.DoesNotExist, ValueError, ValidationError):
            # ValueError/ValidationError handles cases where the scanned QR isn't a valid UUID format
            return JsonResponse({
                'status': 'error', 
                'message': '🚨 COUNTERFEIT ALERT: This tag is not registered in our system!'
            }, status=404)