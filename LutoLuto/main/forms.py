from django import forms

from lutoluto.forms import StyledFormMixin

from .models import Recipe


class RecipeForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Recipe
        fields = [
            "title",
            "author_name",
            "summary",
            "category",
            "image_url",
            "prep_minutes",
            "cook_minutes",
            "servings",
            "ingredients",
            "instructions",
        ]
        widgets = {
            "ingredients": forms.Textarea(
                attrs={"rows": 8, "placeholder": "2 cups rice\n500 g chicken thigh\n..."}
            ),
            "instructions": forms.Textarea(
                attrs={"rows": 10, "placeholder": "Heat the oil in a pot.\nSauté the garlic...\n..."}
            ),
            "summary": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_ingredients(self):
        value = self.cleaned_data["ingredients"]
        if not [line for line in value.splitlines() if line.strip()]:
            raise forms.ValidationError("Add at least one ingredient.")
        return value

    def clean_instructions(self):
        value = self.cleaned_data["instructions"]
        if not [line for line in value.splitlines() if line.strip()]:
            raise forms.ValidationError("Add at least one step.")
        return value
