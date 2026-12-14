
from django.urls import path
from . import views

urlpatterns = [
    # Home
    path("", views.home, name="home"),

    # Authentication
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Student
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile_view, name="profile"),

    # Quiz management
    path("quizzes/", views.quiz_list, name="quiz_list"),

    path(
        "quiz/<int:quiz_id>/start/",
        views.start_quiz,
        name="start_quiz"
    ),

    path(
        "attempt/<int:attempt_id>/",
        views.take_quiz,
        name="take_quiz"
    ),

    path(
        "result/<int:attempt_id>/",
        views.quiz_result,
        name="quiz_result"
    ),
]
