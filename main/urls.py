"""
URL configuration for main project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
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
from django.conf import settings
from django.conf.urls.static import static
from user import views as user_views
from vehicle import views as vehicle_views 
from vehicle.views import api_vehicles

urlpatterns = [
    # Put custom /admin/ routes first so they are not overridden
    path('admin/manage_vehicles/', vehicle_views.admin_vehicle_list, name='admin_vehicle_list'),
    path('admin/manage_users/', user_views.admin_user_list, name='admin_user_list'),

    path('admin/vehicle/', vehicle_views.vehicle_list, name='vehicle_list'),
    path('admin/vehicle/add/', vehicle_views.ADD, name='add'),
    path('admin/vehicle/update/<int:id>/', vehicle_views.UPDATE, name='update'),
    path('admin/vehicle/delete/<int:id>/', vehicle_views.DELETE, name='delete'),

    path('admin/users/', user_views.user_list, name='user_list'),
    path('admin/users/add/', user_views.add_user, name='add_user'),
    path('admin/users/update/<int:user_id>/', user_views.update_user, name='update_user'),
    path('admin/users/delete/<int:user_id>/', user_views.delete_user, name='delete_user'),

    path('admin/api/vehicles/', api_vehicles, name='api_vehicles'),

    # Now include actual Django admin
    path('admin/', admin.site.urls),

    # Other apps
    path('', include('core.urls', namespace='core')),
    path('user/', include('user.urls')),
    path('vehicle/', include('vehicle.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
