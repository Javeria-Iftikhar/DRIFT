from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError

# Create your models here.
class Car(models.Model):
    id= models.AutoField(primary_key=True)
    brand= models.CharField(max_length=100)
    model= models.CharField(max_length=100)
    year = models.IntegerField()
    color = models.CharField(max_length=30)
    license_plate = models.CharField(max_length=15, unique=True)
    transmission= models.CharField(max_length=100)
    fuel_type= models.CharField(max_length=100)
    seating_capacity= models.IntegerField()
    rental_price_wd= models.DecimalField(max_digits=10, decimal_places=2)
    rental_price_wod= models.DecimalField(max_digits=10, decimal_places=2)
    image= models.ImageField(upload_to='images/')
    is_available = models.BooleanField(default=True)
    original_price = models.DecimalField(max_digits=10, decimal_places=2)
    overtime_rate = models.DecimalField(max_digits=10, decimal_places=2, default=350)
    fuel_rate = models.DecimalField(max_digits=10, decimal_places=2, default=40)
    

    def __str__(self):
        return f"{self.brand} {self.model} {self.year}"
    
class RentalHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='rentalhistory_set')
    vehicle = models.ForeignKey('Car', on_delete=models.CASCADE)
    rental_date = models.DateTimeField(null=True, blank=True)
    return_date = models.DateTimeField(null=True, blank=True)
    pickup_location = models.CharField(max_length=255)
    dropoff_location = models.CharField(max_length=255)
    price= models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def is_active(self):
        return self.return_date is None

    def clean(self):
        # Only validate on new rentals
        if not self.pk and RentalHistory.objects.filter(user=self.user, return_date__isnull=True).exists():
            raise ValidationError("This user already has an active rental.")

    def save(self, *args, **kwargs):
        self.full_clean()  # Will trigger clean() and raise ValidationError in admin
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} rented {self.vehicle.brand} on {self.rental_date.strftime('%Y-%m-%d %H:%M')}"

    def rental_count(self):
        return RentalHistory.objects.filter(user=self.user, vehicle=self.vehicle).count()
