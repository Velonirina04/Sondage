from django import forms
from django.contrib.auth.models import User
from .models import Survey, Choice

class SurveyForm(forms.ModelForm):
    allow_multiple_choices = forms.BooleanField(
        label="Autoriser plusieurs réponses",
        required=False,
        widget=forms.CheckboxInput
    )

    class Meta:
        model = Survey
        fields = ['title', 'allow_multiple_choices']
        labels = {
            'title': 'Titre du sondage',
        }

class ChoiceForm(forms.Form):
    choice_text = forms.CharField(max_length=200, label="Option")

class RegistrationForm(forms.Form):
    username = forms.CharField(max_length=150, label="Nom d'utilisateur")
    password = forms.CharField(widget=forms.PasswordInput, label="Mot de passe")
    password_confirm = forms.CharField(widget=forms.PasswordInput, label="Confirmation du mot de passe")
    role = forms.ChoiceField(
        choices=[('user', 'Utilisateur'), ('investigator', 'Enquêteur')],
        widget=forms.RadioSelect,
        label="S'inscrire en tant que"
    )

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom d'utilisateur est déjà pris.")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return cleaned_data

class LoginForm(forms.Form):
    username = forms.CharField(max_length=150, label="Nom d'utilisateur")
    password = forms.CharField(widget=forms.PasswordInput, label="Mot de passe")