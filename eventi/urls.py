from django.urls import path
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path("invitation/<uuid:token>/", views.confirm_invitation, name="confirm_invitation"),
    path("review/", views.moderate, name="moderate"),
    path("propose/", login_required(views.choose_category), name="choose_category"),
    path("games/bestia/", views.propose, {"slug": "games-room", "bestia": True}, name="bestia"),
    path("games/<slug:game>/", views.game, name="game"),
    path("poker/<int:pk>/reserve/", views.reserve, name="reserve"),
    path("", views.home, name="home"),
    path("categorie/<slug:slug>/", views.category, name="category"),
    path("categorie/<slug:slug>/proponi/", views.propose, name="propose"),
    path("eventi/<int:pk>/", views.detail, name="detail"),
    path("eventi/<int:pk>/propose-edit/", views.propose_edit, name="propose_edit"),
    path("accedi/", views.AccountLoginView.as_view(), name="login"),
    path("esci/", LogoutView.as_view(), name="logout"),
    path("registrati/", views.register, name="register"),
]
