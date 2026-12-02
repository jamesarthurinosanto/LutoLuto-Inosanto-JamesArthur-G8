from django.urls import include, path

urlpatterns = [
    path("dashboard/", include("dashboard.urls")),  # LutoLuto admin dashboard
    path("users/", include("users.urls")),
    path("", include("main.urls")),
]
