from django.urls import path

from . import views

app_name = "main"

urlpatterns = [
    path("", views.home, name="home"),
    path("recipes/new/", views.submit_recipe, name="submit"),
    path("recipes/<int:pk>/", views.recipe_detail, name="recipe_detail"),
    path("recipes/<int:pk>/edit/", views.edit_recipe, name="edit"),
    path("recipes/<int:pk>/save/", views.toggle_favorite, name="toggle_favorite"),
]
