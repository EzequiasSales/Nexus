from django.urls import path

from .web_views import (
    evaluate_collaborator,
    home,
    leaderboard,
    my_profile,
    edit_profile,
    skill_catalog,
    team_dashboard,
)

urlpatterns = [
    path("", home, name="home"),
    path("leaderboard/", leaderboard, name="leaderboard"),
    path("me/", my_profile, name="my_profile"),
    path("me/editar/", edit_profile, name="edit_profile"),
    path("lideranca/time/", team_dashboard, name="team_dashboard"),
    path(
        "lideranca/time/<int:user_id>/",
        evaluate_collaborator,
        name="evaluate_collaborator",
    ),
    path("skills/arvore/", skill_catalog, name="skill_catalog"),
]
