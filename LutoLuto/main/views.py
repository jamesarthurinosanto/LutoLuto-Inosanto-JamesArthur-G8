from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from lutoluto.utils import querystring_without_page

from .forms import RecipeForm
from .models import Favorite, Recipe

PAGE_SIZE = 12


def home(request):
    """Public list of approved recipes, with search and category filter."""
    recipes = Recipe.objects.approved().select_related("author")

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    if q:
        recipes = recipes.filter(
            Q(title__icontains=q) | Q(summary__icontains=q) | Q(ingredients__icontains=q)
        )
    if category in Recipe.Category.values:
        recipes = recipes.filter(category=category)
    else:
        category = ""

    paginator = Paginator(recipes, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "main/home.html",
        {
            "page_obj": page_obj,
            "result_count": paginator.count,
            "q": q,
            "category": category,
            "categories": Recipe.Category.choices,
            "querystring": querystring_without_page(request),
        },
    )


def recipe_detail(request, pk):
    """Full recipe page with its author."""
    recipe = get_object_or_404(Recipe.objects.select_related("author"), pk=pk)

    # Unapproved recipes are only visible to their (logged-in) author.
    if not recipe.is_approved:
        user = request.user
        if not (user.is_authenticated and recipe.author_id == user.pk):
            raise Http404("Recipe not found")

    is_saved = (
        request.user.is_authenticated
        and Favorite.objects.filter(user=request.user, recipe=recipe).exists()
    )
    return render(request, "main/recipe_detail.html", {"recipe": recipe, "is_saved": is_saved})


def submit_recipe(request):
    """Add a recipe (no login needed). It is NOT published until it is approved."""
    initial = {}
    if request.user.is_authenticated:
        initial["author_name"] = request.user.display_name
    form = RecipeForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        recipe = form.save(commit=False)
        recipe.author = request.user if request.user.is_authenticated else None
        recipe.status = Recipe.Status.PENDING
        recipe.save()
        messages.success(
            request,
            "Thanks! Your recipe was sent for review. "
            "It will appear on the site once it is approved.",
        )
        if request.user.is_authenticated:
            return redirect("users:my_recipes")
        return redirect("main:home")
    return render(
        request,
        "main/recipe_form.html",
        {
            "form": form,
            "heading": "Share a recipe",
            "intro": "Submissions are reviewed by an admin before they appear on the site.",
            "submit_label": "Send for review",
        },
    )


@login_required
def edit_recipe(request, pk):
    """Authors can fix a pending or rejected recipe; saving re-submits it."""
    recipe = get_object_or_404(Recipe, pk=pk, author=request.user)
    if recipe.is_approved:
        messages.info(request, "Approved recipes can only be changed by an admin.")
        return redirect(recipe)

    form = RecipeForm(request.POST or None, instance=recipe)
    if request.method == "POST" and form.is_valid():
        recipe = form.save(commit=False)
        recipe.status = Recipe.Status.PENDING
        recipe.admin_note = ""
        recipe.reviewed_at = None
        recipe.save()
        messages.success(request, "Your changes were saved and sent for review again.")
        return redirect("users:my_recipes")
    return render(
        request,
        "main/recipe_form.html",
        {
            "form": form,
            "heading": "Edit your recipe",
            "intro": "Saving sends it back to the admin for review.",
            "submit_label": "Save and resubmit",
        },
    )


@login_required
@require_POST
def toggle_favorite(request, pk):
    """Select (save) or unselect a recipe."""
    recipe = get_object_or_404(Recipe.objects.approved(), pk=pk)
    favorite, created = Favorite.objects.get_or_create(user=request.user, recipe=recipe)
    if created:
        messages.success(request, f"Saved “{recipe.title}” to your list.")
    else:
        favorite.delete()
        messages.info(request, f"Removed “{recipe.title}” from your list.")

    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        next_url = recipe.get_absolute_url()
    return redirect(next_url)
