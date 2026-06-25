from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path("", views.index, name="home"),
    path("login-signup/", views.login_signup, name="Login-Signup"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
]
