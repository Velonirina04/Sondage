from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User, Group
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Survey, Choice, Vote
from .forms import SurveyForm, ChoiceForm, RegistrationForm, LoginForm

def index(request):
    surveys = Survey.objects.order_by('-pub_date')
    return render(request, 'survey/index.html', {'surveys': surveys})

def stats(request):
    surveys = Survey.objects.order_by('pub_date')
    survey_titles = [survey.title for survey in surveys]
    vote_counts = [Vote.objects.filter(survey=survey).count() for survey in surveys]
    return render(request, 'survey/stats.html', {
        'survey_titles': survey_titles,
        'vote_counts': vote_counts,
    })

@login_required
def my_surveys(request):
    if not request.user.groups.filter(name='Investigators').exists() and not request.user.is_superuser:
        return redirect('survey:index')
    surveys = Survey.objects.filter(creator=request.user).order_by('-pub_date')
    return render(request, 'survey/my_surveys.html', {'surveys': surveys})

def detail(request, survey_id):
    survey = get_object_or_404(Survey, pk=survey_id)
    has_voted = False
    is_investigator = request.user.is_authenticated and (request.user.groups.filter(name='Investigators').exists() or request.user.is_superuser)
    if request.user.is_authenticated and not is_investigator:
        has_voted = Vote.objects.filter(user=request.user, survey=survey).exists()
    return render(request, 'survey/detail.html', {
        'survey': survey,
        'has_voted': has_voted,
        'is_investigator': is_investigator,
    })

def results(request, survey_id):
    survey = get_object_or_404(Survey, pk=survey_id)
    return render(request, 'survey/results.html', {'survey': survey})

@login_required
def vote(request, survey_id):
    survey = get_object_or_404(Survey, pk=survey_id)
    if request.user.groups.filter(name='Investigators').exists() or request.user.is_superuser:
        return render(request, 'survey/detail.html', {
            'survey': survey,
            'error_message': "Vous ne pouvez pas voter en tant qu'enquêteur.",
            'is_investigator': True,
        })
    if Vote.objects.filter(user=request.user, survey=survey).exists():
        return render(request, 'survey/detail.html', {
            'survey': survey,
            'error_message': "Vous avez déjà voté pour ce sondage.",
            'has_voted': True,
            'is_investigator': False,
        })
    if request.method == 'POST':
        selected_choices = request.POST.getlist('choices') if survey.allow_multiple_choices else [request.POST.get('choice')]
        if not selected_choices or not any(selected_choices):
            return render(request, 'survey/detail.html', {
                'survey': survey,
                'error_message': "Vous n'avez pas sélectionné d'option.",
                'has_voted': False,
                'is_investigator': False,
            })
        try:
            for choice_id in selected_choices:
                selected_choice = survey.choice_set.get(pk=choice_id)
                if not survey.allow_multiple_choices and len(selected_choices) > 1:
                    return render(request, 'survey/detail.html', {
                        'survey': survey,
                        'error_message': "Ce sondage ne permet qu'une seule réponse.",
                        'has_voted': False,
                        'is_investigator': False,
                    })
                selected_choice.votes += 1
                selected_choice.save()
                Vote.objects.create(user=request.user, survey=survey, choice=selected_choice)
            return HttpResponseRedirect(reverse('survey:results', args=(survey.id,)))
        except (KeyError, Choice.DoesNotExist):
            return render(request, 'survey/detail.html', {
                'survey': survey,
                'error_message': "Une ou plusieurs options sélectionnées sont invalides.",
                'has_voted': False,
                'is_investigator': False,
            })
    return render(request, 'survey/detail.html', {
        'survey': survey,
        'has_voted': False,
        'is_investigator': False,
    })

@login_required
def create_survey(request):
    if not request.user.groups.filter(name='Investigators').exists() and not request.user.is_superuser:
        return redirect('survey:index')
    if request.method == 'POST':
        survey_form = SurveyForm(request.POST)
        choice_texts = request.POST.getlist('choices')
        if survey_form.is_valid() and len([text for text in choice_texts if text.strip()]) >= 2:
            survey = survey_form.save(commit=False)
            survey.creator = request.user
            survey.save()
            for text in choice_texts:
                if text.strip():
                    Choice.objects.create(survey=survey, choice_text=text)
            return redirect('survey:index')
        else:
            return render(request, 'survey/create_survey.html', {
                'survey_form': survey_form,
                'error_message': "Veuillez fournir au moins deux options valides.",
                'choices': choice_texts,
            })
    else:
        survey_form = SurveyForm()
    return render(request, 'survey/create_survey.html', {
        'survey_form': survey_form,
        'choices': ['', ''], 
    })

@login_required
def edit_survey(request, survey_id):
    survey = get_object_or_404(Survey, pk=survey_id)
    if survey.creator != request.user and not request.user.is_superuser:
        return redirect('survey:index')
    if request.method == 'POST':
        survey_form = SurveyForm(request.POST, instance=survey)
        choice_texts = request.POST.getlist('choices')
        if survey_form.is_valid() and len([text for text in choice_texts if text.strip()]) >= 2:
            survey_form.save()

            survey.choice_set.all().delete()
            for text in choice_texts:
                if text.strip():
                    Choice.objects.create(survey=survey, choice_text=text)
            messages.success(request, "Sondage modifié avec succès.")
            return redirect('survey:my_surveys')
        else:
            return render(request, 'survey/edit_survey.html', {
                'survey_form': survey_form,
                'error_message': "Veuillez fournir au moins deux options valides.",
                'choices': choice_texts,
                'survey': survey,
            })
    else:
        survey_form = SurveyForm(instance=survey)
        choices = [choice.choice_text for choice in survey.choice_set.all()]
    return render(request, 'survey/edit_survey.html', {
        'survey_form': survey_form,
        'choices': choices,
        'survey': survey,
    })

@login_required
def delete_survey(request, survey_id):
    survey = get_object_or_404(Survey, pk=survey_id)
    if survey.creator == request.user or request.user.is_superuser:
        survey.delete()
    return redirect('survey:index')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('survey:index')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                next_url = request.GET.get('next', reverse('survey:index'))
                return redirect(next_url)
            else:
                messages.error(request, "Nom d'utilisateur ou mot de passe incorrect.")
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = LoginForm()
    return render(request, 'survey/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('survey:index')

def register(request):
    if request.user.is_authenticated:
        return redirect('survey:index')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            role = form.cleaned_data['role']
            user = User.objects.create_user(username=username, password=password)
            user.set_password(password)  
            user.save()
            if role == 'investigator':
                group, _ = Group.objects.get_or_create(name='Investigators')
                user.groups.add(group)
            else:
                group, _ = Group.objects.get_or_create(name='Utilisateurs')
                user.groups.add(group)
            login(request, user)
            messages.success(request, "Inscription réussie ! Bienvenue.")
            return redirect('survey:index')
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = RegistrationForm()
    return render(request, 'survey/register.html', {'form': form})