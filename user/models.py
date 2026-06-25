from django.contrib.auth.models import AbstractUser
from django.db import models
from django.contrib import admin

class User(AbstractUser):
    is_customer = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    name = models.CharField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=False, unique=True)
    address = models.CharField(max_length=500, blank=True, null=True)
    account_balance = models.DecimalField(max_digits=10,decimal_places=2,default=0.00)
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, null=True)

    def save(self, *args, **kwargs):
        if self.is_admin:
            self.is_staff = True
            self.is_superuser = True
        self.name = f"{self.first_name} {self.last_name}".strip()
        super().save(*args, **kwargs)

class PaymentDetails(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)  # Changed from OneToOne to ForeignKey
    card_number = models.CharField(max_length=19)  # For formatted number with spaces
    card_expiry_month = models.CharField(max_length=2)
    card_expiry_year = models.CharField(max_length=2)
    card_cvv = models.CharField(max_length=3)
    is_default = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_default', '-created_at']
        
    def __str__(self):
        return f"Card ending with {self.card_number[-4:]}"

class UserAdmin(admin.ModelAdmin):
    list_display = ('name','first_name','last_name' 'email','phone_number',)
    search_fields = ('first_name','last_name','email')


class RentalAdmin(admin.ModelAdmin):
    list_display = ('user', 'vehicle', 'rental_date', 'return_date')  # assuming these fields exist
    list_filter = ('rental_date', 'return_date')
    search_fields = ('user__username', 'vehicle__car_model')