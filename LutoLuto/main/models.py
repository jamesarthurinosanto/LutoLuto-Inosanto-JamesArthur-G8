from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class RecipeQuerySet(models.QuerySet):
    def approved(self):
        return self.filter(status=Recipe.Status.APPROVED)

    def pending(self):
        return self.filter(status=Recipe.Status.PENDING)


class Recipe(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    class Category(models.TextChoices):
        BREAKFAST = "breakfast", "Breakfast"
        MAIN = "main", "Main dishes"
        SOUP = "soup", "Soups & stews"
        RICE_NOODLES = "rice-noodles", "Rice & noodles"
        SEAFOOD = "seafood", "Seafood"
        VEGETABLE = "vegetable", "Vegetables"
        SNACK = "snack", "Snacks & appetizers"
        DESSERT = "dessert", "Desserts"
        DRINK = "drink", "Drinks"

    title = models.CharField(max_length=150)
    summary = models.CharField(
        max_length=300, help_text="One or two sentences that describe the dish."
    )
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.MAIN
    )
    image_url = models.URLField(
        "Photo link", max_length=500, blank=True, help_text="Optional. A link to a photo of the dish."
    )
    prep_minutes = models.PositiveSmallIntegerField("Prep time (minutes)", default=0)
    cook_minutes = models.PositiveSmallIntegerField("Cook time (minutes)", default=0)
    servings = models.PositiveSmallIntegerField(default=4, validators=[MinValueValidator(1)])
    ingredients = models.TextField(help_text="One ingredient per line.")
    instructions = models.TextField(help_text="One step per line.")

    author_name = models.CharField(
        "Your name", max_length=100, default="", help_text="Shown as the recipe's author."
    )
    # Optional link to an account. Anyone can share a recipe without logging in.
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recipes",
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    admin_note = models.TextField(
        "Note to author", blank=True, help_text="Shown to the author, e.g. why it was rejected."
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = RecipeQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("main:recipe_detail", args=[self.pk])

    @property
    def author_label(self):
        if self.author_name:
            return self.author_name
        if self.author_id:
            return self.author.display_name
        return "Anonymous"

    @property
    def is_approved(self):
        return self.status == self.Status.APPROVED

    @property
    def total_minutes(self):
        return self.prep_minutes + self.cook_minutes

    @property
    def ingredient_list(self):
        return [line.strip() for line in self.ingredients.splitlines() if line.strip()]

    @property
    def step_list(self):
        return [line.strip() for line in self.instructions.splitlines() if line.strip()]


class Favorite(models.Model):
    """A recipe a user has selected to save."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites"
    )
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "recipe"], name="unique_favorite")
        ]

    def __str__(self):
        return f"{self.user_id} saved {self.recipe_id}"
