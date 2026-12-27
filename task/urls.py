from django.urls import path
from . import views

urlpatterns = [
    path('result/<slug:task_id>/', views.get_result),
]