from django.urls import path
from . import views

app_name = 'survey'
urlpatterns = [
    path('', views.index, name='index'),
    path('stats/', views.stats, name='stats'),
    path('my_surveys/', views.my_surveys, name='my_surveys'),
    path('<int:survey_id>/', views.detail, name='detail'),
    path('<int:survey_id>/vote/', views.vote, name='vote'),
    path('<int:survey_id>/results/', views.results, name='results'),
    path('create/', views.create_survey, name='create_survey'),
    path('<int:survey_id>/edit/', views.edit_survey, name='edit_survey'),
    path('<int:survey_id>/delete/', views.delete_survey, name='delete_survey'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
]