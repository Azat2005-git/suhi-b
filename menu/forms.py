from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Order, Profile


# --- ФОРМА ЗАКАЗА ---
class OrderCreateForm(forms.ModelForm):
    TIME_CHOICES = [
        ('ASAP', 'Как можно быстрее'),
        ('1_HOUR', 'В течение часа'),
        ('2_HOURS', 'В течение 2-х часов'),
        ('EVENING', 'Вечером (к 19:00)'),
    ]

    delivery_time = forms.ChoiceField(choices=TIME_CHOICES, label="Когда привезти?",
                                      widget=forms.Select(attrs={'class': 'form-select'}))

    class Meta:
        model = Order
        fields = ['first_name', 'phone', 'delivery_method', 'shore', 'address', 'delivery_time', 'comment']
        widgets = {
            'delivery_method': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'shore': forms.RadioSelect(attrs={'class': 'form-check-input'}), # Новое
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Имя'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'id': 'phone-mask'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Улица, дом, кв'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


# --- ФОРМА ПРОФИЛЯ ---
class ProfileEditForm(forms.ModelForm):
    # Добавляем поле для Имени (которое будет поддерживать пробелы)
    full_name = forms.CharField(label="Ваше полное имя", widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(label="Электронная почта", widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Profile
        fields = ['phone', 'address']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 (___) ___-__-__'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Город, улица, дом...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Если профиль уже существует, подтягиваем имя из связанного объекта User
        if self.instance and self.instance.user:
            self.fields['full_name'].initial = self.instance.user.first_name

# --- ФОРМА РЕГИСТРАЦИИ ---
class UserSignupForm(UserCreationForm):
    email = forms.EmailField(label="Email", required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})


# --- ФОРМА ВХОДА ---
class UserLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))