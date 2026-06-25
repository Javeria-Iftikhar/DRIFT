from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Q
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from .models import Car, RentalHistory
from datetime import datetime
import math
from django.db import IntegrityError

@staff_member_required
def admin_vehicle_list(request):
    vehicles = Car.objects.annotate(rental_count=Count('rentalhistory')).order_by('-rental_count')
    return render(request, 'admin/vehicle_list.html', {'vec': vehicles})

def car_list(request):
    cars = Car.objects.filter(is_available=True).order_by('id')
    
    brand = request.GET.get('brand')
    if brand:
        cars = cars.filter(brand__icontains=brand)
    
    fuel = request.GET.get('fuel')
    if fuel:
        cars = cars.filter(fuel_type=fuel)
    
    sort = request.GET.get('sort')
    if sort == 'price_asc':
        cars = cars.order_by('rental_price_wod')
    elif sort == 'price_desc':
        cars = cars.order_by('-rental_price_wod')
    elif sort == 'best_seller':
        cars = cars.order_by('-id')
    
    data = {
        'cars': cars
    }
    return render(request, 'vehicle/car_list.html', data)

def car_detail(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    return render(request, 'vehicle/car_detail.html', {'car': car})

def initiate_booking(request, car_id, booking_type):
    car = get_object_or_404(Car, id=car_id)
    
    if request.method == 'POST':
        try:
            pickup_time = datetime.strptime(request.POST.get('pickup_time'), '%Y-%m-%dT%H:%M')
            dropoff_time = datetime.strptime(request.POST.get('dropoff_time'), '%Y-%m-%dT%H:%M')
            
            
                
            delta = dropoff_time - pickup_time
            num_days = math.ceil(delta.total_seconds() / 86400)

            same_location = request.POST.get('sameLocation') == 'on'
            dropoff_location = request.POST.get('pickup_location') if same_location else request.POST.get('dropoff_location')

            request.session['booking_info'] = {
                'car_id': car.id,
                'car_name': f"{car.brand} {car.model}",
                'booking_type': booking_type,
                'price': float(car.rental_price_wd) if booking_type == 'with_driver' else float(car.rental_price_wod),
                'image_url': car.image.url if car.image else None,
                'pickup_location': request.POST.get('pickup_location'),
                'dropoff_location': dropoff_location,
                'pickup_time': request.POST.get('pickup_time'),
                'dropoff_time': request.POST.get('dropoff_time'),
                'num_days': num_days,
            }
            
            return redirect('checkout')
            
        except Exception as e:
            return render(request, 'car_list.html', {
                'error': f'Invalid data: {str(e)}',
                'car': car
            })
    
    return render(request, 'car_list.html', {'car': car})

def display(request):  
    cars = Car.objects.filter(is_available=True).order_by('id')
    data={
        'cars': cars
    }
    return render(request, 'vehicle/display.html', data)

def profile(request):
    return render(request, 'user/profile.html')

def checkout(request):
    booking_info = request.session.get('booking_info')
    if not booking_info:
        messages.warning(request, "Please select a car to book first.")
        return redirect('car-list')
    
    pickup_datetime = datetime.strptime(booking_info['pickup_time'], '%Y-%m-%dT%H:%M')
    dropoff_datetime = datetime.strptime(booking_info['dropoff_time'], '%Y-%m-%dT%H:%M')
    
    context = {
        'booking_info': booking_info,
        'car': get_object_or_404(Car, id=booking_info.get('car_id')),
        'pickup_date': pickup_datetime.strftime('%m/%d/%Y'),
        'pickup_time': pickup_datetime.strftime('%H:%M'),
        'dropoff_date': dropoff_datetime.strftime('%m/%d/%Y'),
        'dropoff_time': dropoff_datetime.strftime('%H:%M'),
        'total_amount': booking_info['price'] * booking_info['num_days'] + 225
    }
    
    return render(request, 'payment/checkout.html', context)

def vehicle_list(request, id=None):
    if id:
        vehicle = get_object_or_404(Car, id=id)
        rental_history = RentalHistory.objects.filter(vehicle=vehicle).select_related('user').order_by('-rental_date')
        rental_count = rental_history.count()
        
        context = {
            'vehicle': vehicle,
            'rental_history': rental_history,
            'rental_count': rental_count,
            'show_details': True
        }
        return render(request, 'admin/vehicle_list.html', context)
    
    vec = Car.objects.annotate(rental_count=Count('rentalhistory')).order_by('-rental_count')
    context = {
        'vec': vec,
        'show_details': False
    }
    return render(request, 'admin/vehicle_list.html', context)

def ADD(request):
    if request.method != 'POST':
        return redirect('vehicle_list')

    try:
        license_plate = request.POST.get('license_plate', '').strip().upper()
        if not license_plate:
            messages.error(request, "License plate is required")
            return redirect('vehicle_list')

        if Car.objects.filter(license_plate__iexact=license_plate).exists():
            messages.error(request, f"License plate {license_plate} already exists")
            return redirect('vehicle_list')

        Car.objects.create(
            
            brand=request.POST.get('brand'),
            model=request.POST.get('model'),
            year=request.POST.get('year'),
            color=request.POST.get('color'),
            license_plate=license_plate,
            transmission=request.POST.get('transmission'),
            fuel_type=request.POST.get('fuel_type'),
            seating_capacity=int(request.POST.get('seating_capacity', 0)),
            rental_price_wd=request.POST.get('rental_price_wd'),
            rental_price_wod=request.POST.get('rental_price_wod'),
            image=request.FILES.get('image'),
            is_available=request.POST.get('is_available') == 'True',
            original_price=request.POST.get('original_price'),
            overtime_rate=request.POST.get('overtime_rate'),
            fuel_rate=request.POST.get('fuel_rate'),
        )
        
        messages.success(request, 'Vehicle added successfully!')
        return redirect('vehicle_list')

    except (ValueError, IntegrityError) as e:
        error_msg = "Invalid data" if isinstance(e, ValueError) else "Duplicate license plate"
        messages.error(request, f"Error: {error_msg}")
        return redirect('vehicle_list')

def UPDATE(request, id):
    vehicle = get_object_or_404(Car, id=id)

    if request.method == 'POST':
        try:
            # Ensure required fields are provided
            required_fields = [ 'brand', 'model', 'year', 'color', 'license_plate']
            for field in required_fields:
                if not request.POST.get(field):
                    messages.error(request, f"{field.replace('_', ' ').title()} is required")
                    return redirect('vehicle_list')

            # Update all fields
           
            vehicle.brand = request.POST.get('brand')
            vehicle.model = request.POST.get('model')
            vehicle.year = request.POST.get('year')
            vehicle.color = request.POST.get('color')
            
            license_plate = request.POST.get('license_plate', '').strip().upper()
            if license_plate != vehicle.license_plate:
                if Car.objects.filter(license_plate__iexact=license_plate).exists():
                    messages.error(request, "This license plate is already in use")
                    return redirect('vehicle_list')
                vehicle.license_plate = license_plate
            
            vehicle.transmission = request.POST.get('transmission')
            vehicle.fuel_type = request.POST.get('fuel_type')
            vehicle.seating_capacity = int(request.POST.get('seating_capacity', 0))
            vehicle.is_available = request.POST.get('is_available') == 'True'
            vehicle.rental_price_wd = request.POST.get('rental_price_wd')
            vehicle.rental_price_wod = request.POST.get('rental_price_wod')
            vehicle.original_price = request.POST.get('original_price')
            vehicle.overtime_rate = request.POST.get('overtime_rate')
            vehicle.fuel_rate = request.POST.get('fuel_rate')

            if 'image' in request.FILES:
                vehicle.image = request.FILES['image']

            vehicle.save()
            messages.success(request, 'Vehicle updated successfully!')
            return redirect('vehicle_list')

        except Exception as e:
            messages.error(request, f"Error updating vehicle: {str(e)}")
            return redirect('vehicle_list')

    return redirect('vehicle_list')

def DELETE(request,id):
    vec=Car.objects.filter(id=id)
    vec.delete()
    return redirect('vehicle_list')

def api_vehicles(request):
    vehicles = Car.objects.annotate(
        rental_count=Count('rentalhistory')
    )
    
    if 'search' in request.GET:
        search = request.GET['search'].strip()
        if search:
            vehicles = vehicles.filter(
                Q(brand__icontains=search) |
                Q(model__icontains=search) |
                Q(license_plate__icontains=search)
            )
    
    sort = request.GET.get('sort', 'az')
    if sort == 'az':
        vehicles = vehicles.order_by('brand')
    elif sort == 'za':
        vehicles = vehicles.order_by('-brand')
    elif sort == 'rental_high':
        vehicles = vehicles.order_by('-rental_count')
    elif sort == 'rental_low':
        vehicles = vehicles.order_by('rental_count')
    
    data = []
    for vehicle in vehicles:
        data.append({
            "pk": vehicle.id,
            "fields": {
                
                "brand": vehicle.brand,
                "model": vehicle.model,
                "year": vehicle.year,
                "color": vehicle.color,
                "license_plate": vehicle.license_plate,
                "transmission": vehicle.transmission,
                "fuel_type": vehicle.fuel_type,
                "seating_capacity": vehicle.seating_capacity,
                "rental_price_wd": str(vehicle.rental_price_wd),
                "rental_price_wod": str(vehicle.rental_price_wod),
                "rental_count": vehicle.rental_count,
                "is_available": vehicle.is_available,
                "original_price": str(vehicle.original_price),
                "overtime_rate": str(vehicle.overtime_rate),
                "fuel_rate": str(vehicle.fuel_rate)
            }
        })
    
    return JsonResponse(data, safe=False)