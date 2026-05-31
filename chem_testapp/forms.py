from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class SimpleUserCreationForm(UserCreationForm):
    password1 = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text="Можно использовать простой пароль"
    )

    password2 = forms.CharField(
        label="Подтверждение пароля",
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        strip=False,
        help_text="Введите тот же пароль еще раз"
    )

    class Meta:
        model = User
        fields = ("username", "password1", "password2")
        help_texts = {
            'username': 'Можно использовать любое имя пользователя',
        }

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Пароли не совпадают")
        return password2