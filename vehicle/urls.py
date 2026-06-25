from django.urls import path
from . import views

urlpatterns = [
    path('', views.car_list , name='car-list'),
    path('vehicle/', views.display, name='display'),
    path('profile/', views.profile, name='profile'),
    path('checkout/', views.checkout, name='checkout'),
    path('car/<int:car_id>/', views.car_detail, name='car-detail'),
    path('book/<int:car_id>/<str:booking_type>/', views.initiate_booking, name='initiate-booking'),
]