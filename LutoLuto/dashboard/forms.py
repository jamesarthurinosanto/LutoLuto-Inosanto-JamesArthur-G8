from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from lutoluto.forms import StyledFormMixin
from main.forms import RecipeForm

User = get_user_model()


class AdminRecipeForm(RecipeForm):
    """Recipe form with the extra fields only an admin can change."""

    class Meta(RecipeForm.Meta):
        fields = RecipeForm.Meta.fields + ["author", "status", "admin_note"]
        widgets = {
            **RecipeForm.Meta.widgets,
            "admin_note": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["author"].queryset = User.objects.order_by("email")
        self.fields["author"].label = "Linked account (optional)"


class UserBaseForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["is_active"].label = "Account is active"
        self.fields["is_active"].help_text = "Untick to block this person from logging in."

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if len(email) > 150:
            raise forms.ValidationError("Email is too long (150 characters max).")
        clash = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class UserCreateForm(UserBaseForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].initial = True

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class UserEditForm(UserBaseForm):
    password = forms.CharField(
        label="New password",
        required=False,
        help_text="Leave blank to keep the current password.",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_password(self):
        password = self.cleaned_data["password"]
        if password:
            validate_password(password, self.instance)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password"):
            user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user
