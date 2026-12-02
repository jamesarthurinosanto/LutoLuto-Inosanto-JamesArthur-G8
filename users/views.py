from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render, resolve_url

from main.models import Favorite, Recipe

from .forms import LoginForm, PasswordForm, ProfileForm, RegisterForm


class LutoLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        if self.request.user.is_admin:
            return resolve_url("dashboard:index")
        return resolve_url(settings.LOGIN_REDIRECT_URL)


def register(request):
    if request.user.is_authenticated:
        return redirect("main:home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="users.backends.EmailBackend")
        messages.success(request, f"Welcome to LutoLuto, {user.first_name}!")
        return redirect("main:home")
    return render(request, "users/register.html", {"form": form})


@login_required
def account(request):
    profile_form = ProfileForm(instance=request.user)
    password_form = PasswordForm(request.user)

    if request.method == "POST":
        if "save_profile" in request.POST:
            profile_form = ProfileForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Your profile was updated.")
                return redirect("users:account")
        elif "change_password" in request.POST:
            password_form = PasswordForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Your password was changed.")
                return redirect("users:account")

    return render(
        request,
        "users/account.html",
        {"profile_form": profile_form, "password_form": password_form},
    )


@login_required
def my_recipes(request):
    recipes = request.user.recipes.all()
    return render(request, "users/my_recipes.html", {"recipes": recipes})


@login_required
def saved_recipes(request):
    favorites = (
        Favorite.objects.filter(user=request.user, recipe__status=Recipe.Status.APPROVED)
        .select_related("recipe__author")
        .order_by("-created_at")
    )
    recipes = [favorite.recipe for favorite in favorites]
    return render(request, "users/saved.html", {"recipes": recipes})
