from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from lutoluto.utils import querystring_without_page
from main.models import Recipe

from .forms import AdminRecipeForm, UserCreateForm, UserEditForm

User = get_user_model()
PAGE_SIZE = 15


# --------------------------------------------------------------------------
# Overview
# --------------------------------------------------------------------------
def index(request):
    counts = Recipe.objects.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status=Recipe.Status.PENDING)),
        approved=Count("id", filter=Q(status=Recipe.Status.APPROVED)),
        rejected=Count("id", filter=Q(status=Recipe.Status.REJECTED)),
    )
    queue = Recipe.objects.pending().select_related("author").order_by("created_at")[:6]
    return render(
        request,
        "dashboard/index.html",
        {"counts": counts, "user_count": User.objects.count(), "queue": queue},
    )


# --------------------------------------------------------------------------
# Recipes: list / review / create / edit / delete
# --------------------------------------------------------------------------
def recipe_list(request):
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()

    recipes = Recipe.objects.select_related("author")
    if status in Recipe.Status.values:
        recipes = recipes.filter(status=status)
    else:
        status = ""
    if q:
        recipes = recipes.filter(
            Q(title__icontains=q)
            | Q(author_name__icontains=q)
            | Q(author__email__icontains=q)
        )

    page_obj = Paginator(recipes, PAGE_SIZE).get_page(request.GET.get("page"))
    status_counts = dict(
        Recipe.objects.values_list("status").annotate(n=Count("id")).order_by()
    )
    tabs = [("", "All", sum(status_counts.values()))] + [
        (value, label, status_counts.get(value, 0)) for value, label in Recipe.Status.choices
    ]
    return render(
        request,
        "dashboard/recipe_list.html",
        {
            "page_obj": page_obj,
            "status": status,
            "q": q,
            "tabs": tabs,
            "querystring": querystring_without_page(request),
        },
    )


def recipe_review(request, pk):
    recipe = get_object_or_404(Recipe.objects.select_related("author"), pk=pk)
    return render(request, "dashboard/recipe_review.html", {"recipe": recipe})


@require_POST
def recipe_approve(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    recipe.status = Recipe.Status.APPROVED
    recipe.admin_note = ""
    recipe.reviewed_at = timezone.now()
    recipe.save()
    messages.success(request, f"“{recipe.title}” is now live on the site.")
    return redirect(reverse("dashboard:recipe_list") + "?status=pending")


@require_POST
def recipe_reject(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    recipe.status = Recipe.Status.REJECTED
    recipe.admin_note = request.POST.get("admin_note", "").strip()
    recipe.reviewed_at = timezone.now()
    recipe.save()
    messages.success(request, f"“{recipe.title}” was rejected.")
    return redirect(reverse("dashboard:recipe_list") + "?status=pending")


def recipe_create(request):
    form = AdminRecipeForm(request.POST or None, initial={"status": Recipe.Status.APPROVED})
    if request.method == "POST" and form.is_valid():
        recipe = form.save(commit=False)
        recipe.reviewed_at = timezone.now()
        recipe.save()
        messages.success(request, f"“{recipe.title}” was created.")
        return redirect("dashboard:recipe_review", pk=recipe.pk)
    return render(
        request, "dashboard/recipe_form.html", {"form": form, "heading": "New recipe"}
    )


def recipe_edit(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    form = AdminRecipeForm(request.POST or None, instance=recipe)
    if request.method == "POST" and form.is_valid():
        recipe = form.save(commit=False)
        if "status" in form.changed_data:
            recipe.reviewed_at = timezone.now()
        recipe.save()
        messages.success(request, f"“{recipe.title}” was updated.")
        return redirect("dashboard:recipe_review", pk=recipe.pk)
    return render(
        request,
        "dashboard/recipe_form.html",
        {"form": form, "heading": "Edit recipe", "recipe": recipe},
    )


def recipe_delete(request, pk):
    recipe = get_object_or_404(Recipe.objects.select_related("author"), pk=pk)
    if request.method == "POST":
        title = recipe.title
        recipe.delete()
        messages.success(request, f"“{title}” was deleted.")
        return redirect("dashboard:recipe_list")
    return render(request, "dashboard/recipe_confirm_delete.html", {"recipe": recipe})


# --------------------------------------------------------------------------
# Users: list / create / edit / delete
# --------------------------------------------------------------------------
def user_list(request):
    q = request.GET.get("q", "").strip()

    users = User.objects.annotate(recipe_count=Count("recipes")).order_by("email")
    if q:
        users = users.filter(
            Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
        )

    page_obj = Paginator(users, PAGE_SIZE).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/user_list.html",
        {"page_obj": page_obj, "q": q, "querystring": querystring_without_page(request)},
    )


def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, f"Account created for {user.email}.")
        return redirect("dashboard:user_list")
    return render(request, "dashboard/user_form.html", {"form": form, "heading": "New user"})


def user_edit(request, pk):
    target = get_object_or_404(User, pk=pk)
    form = UserEditForm(request.POST or None, instance=target)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{target.email} was updated.")
        return redirect("dashboard:user_list")
    return render(
        request,
        "dashboard/user_form.html",
        {"form": form, "heading": "Edit user", "target": target},
    )


def user_delete(request, pk):
    target = get_object_or_404(User.objects.annotate(recipe_count=Count("recipes")), pk=pk)
    if request.method == "POST":
        email = target.email
        target.delete()
        messages.success(request, f"{email} and their recipes were deleted.")
        return redirect("dashboard:user_list")
    return render(request, "dashboard/user_confirm_delete.html", {"target": target})
