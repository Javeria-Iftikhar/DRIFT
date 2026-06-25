from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from vehicle.models import RentalHistory,Car
from django.contrib import admin,messages
from .models import User,PaymentDetails
from django.db import IntegrityError
from django.http import JsonResponse,HttpResponse
from django.db.models import  Exists, OuterRef,Count
import json
from datetime import datetime
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required

def home(request):
    return render(request, 'core/index.html')

def profile_view(request):
    if not request.user.is_authenticated:
        return redirect('home')
    return render(request, 'user/profile.html', {'user': request.user})
@staff_member_required  # Ensures only admin staff can access
def admin_user_list(request):
    users = User.objects.all()
    return render(request, 'admin/users_list.html', {'users': users})

@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        # Update user data from form submission
        user.first_name = request.POST.get('firstName', user.first_name)
        user.last_name = request.POST.get('lastName', user.last_name)
        user.phone_number = request.POST.get('contact', user.phone_number)
        user.address = request.POST.get('address', user.address)
        user.gender = request.POST.get('gender', user.gender)
        
        # Handle profile picture upload
        if 'profile_pic' in request.FILES:
            # Delete old profile picture if it exists
            if user.profile_pic:
                user.profile_pic.delete(save=False)
            user.profile_pic = request.FILES['profile_pic']
        
        try:
            user.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,    
                    'profile_pic_url': user.profile_pic.url if user.profile_pic else ''
                })
            messages.success(request, 'Profile updated successfully!')
            return redirect('user:profile')
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': str(e)}, status=400)
            messages.error(request, f'Error updating profile: {str(e)}')
            return redirect('user:profile')
    
    return render(request, 'user/profile.html', {'user': user})

from decimal import Decimal
def update_balance(request):
    if request.method == 'POST':
        try:
            # Convert to Decimal instead of float
            deposit_amount = Decimal(request.POST.get('deposit_amount', '0'))
            user = request.user
            user.account_balance += deposit_amount
            user.save()
            return JsonResponse({
                'success': True,
                'new_balance': str(user.account_balance)  # Convert Decimal to string
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)

def deduction(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'}, status=400)
    
    try:
        # First check for active rentals
        booking_info = request.session.get('booking_info')
        if not booking_info:
            return JsonResponse({'success': False, 'error': 'No booking information found'}, status=400)

        car = get_object_or_404(Car, id=booking_info['car_id'])
        user = request.user

        # Check for active rentals (current time < return date)
        active_rental = RentalHistory.objects.filter(
            user=user,
            return_date__gt=timezone.now()
        ).first()
        
        if active_rental:
            return JsonResponse({
                'success': False,
                'error': f'You already have an active rental (until {active_rental.return_date.strftime("%Y-%m-%d %H:%M")}). '
                        f'Please return it before booking another car.',
                'redirect_url': reverse('core:home')
            }, status=400)

        # Check car availability
        pickup_time = timezone.make_aware(datetime.strptime(booking_info['pickup_time'], '%Y-%m-%dT%H:%M'))
        dropoff_time = timezone.make_aware(datetime.strptime(booking_info['dropoff_time'], '%Y-%m-%dT%H:%M'))
        
        if RentalHistory.objects.filter(
            vehicle=car,
            rental_date__lt=dropoff_time,
            return_date__gt=pickup_time
        ).exists():
            return JsonResponse({
                'success': False,
                'error': 'Car already booked for selected period',
                'redirect_url': reverse('core:home')
            }, status=400)

        # If all checks pass, proceed with payment deduction
        deduction_amount = Decimal(request.POST.get('withdraw_amount', '0'))
        if deduction_amount <= 0:
            return JsonResponse({
                'success': False,
                'error': 'Invalid deduction amount'
            }, status=400)

        user.account_balance -= deduction_amount
        user.save()
        
        return JsonResponse({
            'success': True,
            'new_balance': str(user.account_balance)
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)

def rental_history(request, id=None):
    if request.user.is_authenticated:
        user = request.user
        print("User list view called!")  # Add this
    if id:
        user = get_object_or_404(
            User.objects.prefetch_related('payment_details', 'rentalhistory_set'), 
            id=id
        )
    if id:
        print(f"Viewing user ID: {user.id}")
    if id:
        user = get_object_or_404(User)
        rental_history = RentalHistory.objects.filter(user=user).select_related('vehicle').order_by('-rental_date')
        
        # Check for active rental
        has_active_rental = rental_history.filter(return_date__isnull=True).exists()
        
        context = {
            'user': user,
            'rental_history': rental_history,
            'rental_count': rental_history.count(),
            'show_details': True,
            'has_active_rental': has_active_rental
        }
        return render(request, 'user/rental_history.html', context)
    
    # For the list view, annotate each user with active rental status
    users = User.objects.annotate(
        has_active_rental=Exists(
            RentalHistory.objects.filter(
                user=OuterRef('pk'),
                return_date__isnull=True
            )
        )
    ).prefetch_related('rentalhistory_set')
    
    context = {
        'users': users,
        'show_details': False
    }
    return render(request, 'user/rental_history.html', context)
    


def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        print(email, password,user,'print')

        
        if user is not None:
            login(request, user)
            print('user found')
            return redirect('core:home')
        else:
            messages.error(request, 'User not found. Please register.')
            print('user not found')
            # Show the modal by default when returning to the page
            return render(request, 'core/index.html', {'show_modal': True})
    return redirect('core:home')

def login_pay(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        print(email, password,user,'print')

        
        if user is not None:
            login(request, user)
            print('user found')
            return JsonResponse({'success': True})
        else:
            messages.error(request, 'User not found. Please register.')
            print('user not found')
            # Show the modal by default when returning to the page
            return JsonResponse({'success': False, 'error': 'User not found. Please register.'})
    else:
        JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def signup_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return redirect('user:signup')
            
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists')
            return redirect('core:Login-Signup')
            
        user = User.objects.create_user(username=email, email=email, password=password)
        login(request, user)
        return redirect('user:profile')
    
    return redirect('core:home')

def logout_view(request):
    logout(request)
    return redirect('core:home')


@login_required
def save_payment_details(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            # Save payment details
            payment = PaymentDetails.objects.create(
                user=request.user,
                card_number=data['cardNumber'],
                card_expiry_month=data['expiryDate'].split('/')[0],
                card_expiry_year=data['expiryDate'].split('/')[1],
                card_cvv=data['cvv']
            )
            
            # Set all other cards as non-default
            PaymentDetails.objects.filter(user=request.user).exclude(id=payment.id).update(is_default=False)
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def get_payment_details(request):
    if request.user.is_authenticated:
        payment_details = PaymentDetails.objects.filter(user=request.user, is_default=True).first()
        if payment_details:
            return JsonResponse({
                'success': True,
                'cardNumber': payment_details.card_number,
                'expiryDate': f"{payment_details.card_expiry_month}/{payment_details.card_expiry_year}",
                'hasSavedCard': True
            })
    return JsonResponse({'success': True, 'hasSavedCard': False})


def user_list(request, id=None):
    print("User list view called!")  # Add this
    if id:
        user = get_object_or_404(
            User.objects.prefetch_related('payment_details', 'rentalhistory_set'), 
            id=id
        )
    if id:
        print(f"Viewing user ID: {id}")
    if id:
        user = get_object_or_404(User, id=id)
        rental_history = RentalHistory.objects.filter(user=user).select_related('vehicle').order_by('-rental_date')
        
        # Check for active rental
        has_active_rental = rental_history.filter(return_date__isnull=True).exists()
        
        context = {
            'user': user,
            'rental_history': rental_history,
            'rental_count': rental_history.count(),
            'show_details': True,
            'has_active_rental': has_active_rental
        }
        return render(request, 'admin/users_list.html', context)
    
    # For the list view, annotate each user with active rental status
    users = User.objects.annotate(
        has_active_rental=Exists(
            RentalHistory.objects.filter(
                user=OuterRef('pk'),
                return_date__isnull=True
            )
        )
    ).prefetch_related('rentalhistory_set')
    
    context = {
        'users': users,
        'show_details': False
    }
    return render(request, 'admin/users_list.html', context)
    
@login_required
def manage_users(request):
    users = User.objects.all().select_related('paymentdetails').prefetch_related('rentalhistory_set__vehicle')
    return render(request, 'admin/users_list.html', {'users': users})


def add_user(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        email = request.POST.get('email', '')
        phone_number = request.POST.get('phone_number', '')
        password = request.POST.get('password', '')
        is_admin = request.POST.get('is_admin') == 'True'
        is_customer = request.POST.get('is_customer') == 'True'
        is_active = request.POST.get('is_active') == 'True'
        
        username = email  # if username = email in your system

        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                is_admin=is_admin,
                is_customer=is_customer,
                is_active=is_active,
            )
            return redirect('user_list')
        except IntegrityError:
            return HttpResponse("This username already exists.", status=400)

    # If not POST or on error, render the form page or redirect
    return redirect('user_list')


def update_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method != 'POST':
        return render(request, 'admin/users_list.html', {'user': user})  # fixed template name typo
    
    try:
        # Required fields
        required_fields = ['first_name', 'last_name', 'email', 'phone_number']
        for field in required_fields:
            if field not in request.POST or not request.POST[field].strip():
                messages.error(request, f"{field.replace('_', ' ').title()} is required")
                return redirect('update_user', user_id=user_id)
        
        # Update basic info
        user.first_name = request.POST['first_name'].strip()
        user.last_name = request.POST['last_name'].strip()
        user.name = f"{user.first_name} {user.last_name}"
        user.email = request.POST['email'].strip()
        user.phone_number = request.POST['phone_number'].strip()
        
        # Update password if provided
        if password := request.POST.get('password'):
            user.set_password(password)  # Properly hash the password
        
        # Update boolean fields safely
        user.is_admin = request.POST.get('is_admin', '').lower() == 'true'
        user.is_customer = request.POST.get('is_customer', '').lower() == 'true'
        user.is_active = request.POST.get('is_active', '').lower() == 'true'
        
        user.save()
        
        # Update payment details if all fields provided
        card_number = request.POST.get('card_number')
        card_cvv = request.POST.get('card_cvv')
        card_expiration_date = request.POST.get('card_expiration_date')
        
        if all([card_number, card_cvv, card_expiration_date]):
            # Parse expiration date (expected MM/YY or MM-YY)
            if '/' in card_expiration_date:
                exp_month, exp_year = card_expiration_date.split('/')
            elif '-' in card_expiration_date:
                exp_month, exp_year = card_expiration_date.split('-')
            else:
                messages.error(request, "Invalid expiration date format. Use MM/YY or MM-YY")
                return redirect('update_user', user_id=user_id)
            
            exp_month = exp_month.zfill(2)
            exp_year = exp_year.zfill(2)
            
            # Get or create default payment card for user
            payment, created = PaymentDetails.objects.get_or_create(user=user, is_default=True)
            payment.card_number = card_number.strip()
            payment.card_cvv = card_cvv.strip()
            payment.card_expiry_month = exp_month
            payment.card_expiry_year = exp_year
            payment.save()
        
        messages.success(request, "User updated successfully")
        return redirect('user_list')
    
    except Exception as e:
        messages.error(request, f"Error updating user: {str(e)}")
        return redirect('update_user', user_id=user_id)






def delete_user(request, user_id):
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id)
        user.delete()
        messages.success(request, 'User deleted successfully')
        return redirect('user_list')  # Make sure this URL name matches
    return redirect('user_list')  # your actual list view name





@login_required
def add_payment_details(request):
    if request.method == 'POST':
        card_number = request.POST.get('card_number')
        card_cvv = request.POST.get('card_cvv')
        card_expiration_date = request.POST.get('card_expiration_date')  # expected format MM/YY or MM-YY

        if not (card_number and card_cvv and card_expiration_date):
            return HttpResponse("Missing payment details.", status=400)

        # Parse expiration date into month and year
        if '/' in card_expiration_date:
            exp_month, exp_year = card_expiration_date.split('/')
        elif '-' in card_expiration_date:
            exp_month, exp_year = card_expiration_date.split('-')
        else:
            return HttpResponse("Invalid expiration date format. Use MM/YY or MM-YY", status=400)

        exp_month = exp_month.zfill(2)
        exp_year = exp_year.zfill(2)

        # Optionally, you might want to set is_default to True only if no other cards exist
        is_default = not PaymentDetails.objects.filter(user=request.user).exists()

        payment_details = PaymentDetails(
            user=request.user,
            card_number=card_number.strip(),
            card_cvv=card_cvv.strip(),
            card_expiry_month=exp_month,
            card_expiry_year=exp_year,
            is_default=is_default
        )
        payment_details.save()
        return HttpResponse("Payment details saved successfully!")

    return redirect('user_list')




@login_required
def user_rental_history(request, user_id):
    user = get_object_or_404(User, id=user_id)
    rentals = RentalHistory.objects.filter(user=user).select_related('vehicle')

    context = {
        'user': user,
        'rentals': rentals
    }
    return render(request, 'admin/users_list.html', context)

from django.http import JsonResponse
from django.db.models import Count
from user.models import User

def api_users(request):
    users = User.objects.annotate(
        rental_count=Count('rentalhistory_set')
    )
    
    # Sorting
    sort = request.GET.get('sort', 'admin_first')
    if sort == 'admin_first':
        users = users.order_by('-is_admin', 'first_name')
    elif sort == 'user_first':
        users = users.order_by('is_admin', 'first_name')
    elif sort == 'rental_high':
        users = users.order_by('-rental_count')
    elif sort == 'rental_low':
        users = users.order_by('rental_count')
    else:  # Default alphabetical
        users = users.order_by('first_name')
    
    # Build response
    data = []
    for user in users:
        data.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone_number": user.phone_number or "",
            "is_admin": user.is_admin,
            "is_customer": user.is_customer,
            "is_active": user.is_active,
            "rental_count": user.rental_count
        })
    
    return JsonResponse(data, safe=False)



from django.urls import reverse
def save_rental_details(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'}, status=400)
    
    try:
        booking_info = request.session.get('booking_info')
        if not booking_info:
            return JsonResponse({'success': False, 'error': 'No booking information found'}, status=400)

        car = get_object_or_404(Car, id=booking_info['car_id'])
        user = request.user

        # Check for active rentals (current time < return date)
        active_rental = RentalHistory.objects.filter(
            user=user,
            return_date__gt=timezone.now()
        ).first()
        
        if active_rental:
            return JsonResponse({
        'success': False,
        'error': f'You already have an active rental (until {active_rental.return_date.strftime("%Y-%m-%d %H:%M")}). '
                f'Please return it before booking another car.',
        'redirect_url': reverse('core:home')  # Correct: Uses URL name from urls.py
    }, status=400)

        # Rest of the function remains the same...
        pickup_time = timezone.make_aware(datetime.strptime(booking_info['pickup_time'], '%Y-%m-%dT%H:%M'))
        dropoff_time = timezone.make_aware(datetime.strptime(booking_info['dropoff_time'], '%Y-%m-%dT%H:%M'))
        
        if RentalHistory.objects.filter(
            vehicle=car,
            rental_date__lt=dropoff_time,
            return_date__gt=pickup_time
        ).exists():
            return JsonResponse({
        'success': False,
        'error': 'Car already booked for selected period',
        'redirect_url': reverse('core:home')  # Correct: Uses URL name from urls.py
    }, status=400)

        rental = RentalHistory.objects.create(
            user=user,
            vehicle=car,
            rental_date=pickup_time,
            return_date=dropoff_time,
            pickup_location=booking_info['pickup_location'],
            dropoff_location=booking_info['dropoff_location'],
            price=booking_info['price'] * booking_info['num_days'],
        )
        print(rental,'rental')  

        request.session.pop('booking_info', None)
        return JsonResponse({
            'success': True,
            'rental_id': rental.id,
            'message': 'Car rental booked successfully!'
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


def rent_car(request, car_id):
    if request.method == "POST":
        user = request.user  # Or get from form if admin is assigning
        car = get_object_or_404(Car, id=car_id)

        # Check if user already has an active rental
        active_rental = RentalHistory.objects.filter(user=user, end_date__isnull=True).first()
        if active_rental:
            messages.error(request, "You already have an active car rental.")
            return redirect('some-view-name')  # Change to your view

        # Optionally: Check if car is already rented
        car_already_rented = RentalHistory.objects.filter(car=car, end_date__isnull=True).exists()
        if car_already_rented:
            messages.error(request, "This car is already rented by someone else.")
            return redirect('some-view-name')

        # If no active rental, proceed to create a new rental
        RentalHistory.objects.create(
            user=user,
            car=car,
            start_date=timezone.now()
        )
        messages.success(request, "Car rental started successfully.")
        return redirect('user_list')  # Redirect to your dashboard or list page

    return redirect('user_list')
