from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("login/", views.LutoLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),  # POST only (Django 5)
    path("register/", views.register, name="register"),
    path("account/", views.account, name="account"),
    path("my-recipes/", views.my_recipes, name="my_recipes"),
    path("saved/", views.saved_recipes, name="saved"),
]
