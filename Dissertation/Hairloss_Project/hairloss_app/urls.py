from django.urls import path
from django.views.generic import TemplateView
from .views import index, predict_risk,download_report, register_view, login_view, logout_view

urlpatterns = [
    path('predict_risk/', TemplateView.as_view(template_name='predict.html')),
    path('predict/', predict_risk, name='predict'),
    path("download_report/", download_report, name="download_report"),
    path("register/", register_view, name="register"),
    path("", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
]