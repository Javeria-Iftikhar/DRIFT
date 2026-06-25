from django.urls import path
from . import views

app_name = 'user'

urlpatterns = [
    path('', views.home, name='home'),
    path('profile/', views.profile_view, name='profile'),
    path('update_balance/', views.update_balance, name='update_balance'),
    path('deduction/', views.deduction, name='deduction'),
    path('login/', views.login_view, name='login'),
    path('login_pay/', views.login_pay, name='login_pay'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('rental_history/', views.rental_history, name='rental_history'),
    path('save_rental_details/', views.save_rental_details, name='save_rental_details'),
    path('save_payment_details/', views.save_payment_details, name='save_payment_details'),
    path('get_payment_details/', views.get_payment_details, name='get_payment_details'),
]