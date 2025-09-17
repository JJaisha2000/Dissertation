from django import forms
from ..models import Prediction, UserProfile


class RegisterForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["first_name", "email"]


class PredictionForm(forms.ModelForm):
    class Meta:
        model = Prediction
        fields = ['sebum', 'pH', 'hydration', 'microbial_index']