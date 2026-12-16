from django.urls import path
from .views import optimize_route, dashboard

urlpatterns = [
    path("optimize/", optimize_route, name="optimize-route"),
    path("dashboard/", dashboard, name="dashboard"),
]