import random

from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, Prefetch
from django.utils import timezone
from django.contrib.auth import login, logout
from .forms import RegisterForm, ProfileForm
from .models import (
    Profile,
    Category,
    Quiz,
    Question,
    AnswerOption,
    QuizAttempt,
    UserAnswer,
)
def home(request):
    return render(request, "quiz/home.html")

def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                Profile.objects.create(
                    user=user,
                    full_name=user.get_full_name()
                )

            login(request, user)
            messages.success(
                request, "Account created successfully!"
            )
            return redirect("dashboard")
    else:
        form = RegisterForm()

    return render(
        request,
        "quiz/register.html",
        {"form": form}
    )

def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("dashboard")

        messages.error(
            request,
            "Invalid username or password."
        )

    else:
        form = AuthenticationForm()

    return render(
        request,
        "quiz/login.html",
        {"form": form}
    )

@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("home")

    return redirect("dashboard")

@login_required
def dashboard(request):
    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={
            "full_name": request.user.get_full_name()
        }
    )

    attempts = QuizAttempt.objects.filter(
        user=request.user,
        completed_at__isnull=False
    )
    completed_count = attempts.count()
    average_score = attempts.aggregate(
        average=Avg("percentage")
    )["average"] or 0
    available_quizzes = Quiz.objects.filter(is_active=True).count()

    return render(
        request,
        "quiz/dashboard.html",
        {
            "profile": profile,
            "completed_count": completed_count,
            "average_score": round(average_score),
            "available_quizzes": available_quizzes,
            "recent_attempts": attempts.select_related("quiz")[:5],
        }
    )

@login_required
def profile_view(request):
    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Profile updated successfully!"
            )
            return redirect("profile")
    else:
        form = ProfileForm(instance=profile)

    return render(
        request,
        "quiz/profile.html",
        {"form": form}
    )

@login_required
def quiz_list(request):
    active_quizzes = Quiz.objects.filter(is_active=True)
    categories = Category.objects.filter(
        quizzes__is_active=True
    ).distinct().prefetch_related(
        Prefetch("quizzes", queryset=active_quizzes)
    )

    return render(request, "quiz/quiz_list.html", {
        "categories": categories,
    })

@login_required
@require_POST
def start_quiz(request, quiz_id):
    quiz = get_object_or_404(
        Quiz,
        id=quiz_id,
        is_active=True
    )

    questions = list(quiz.questions.all())

    if not questions:
        messages.error(request, "This quiz has no questions yet.")
        return redirect("quiz_list")

    random.shuffle(questions)

    attempt = QuizAttempt.objects.create(
        user=request.user,
        quiz=quiz,
        total_questions=len(questions)
    )

    request.session[f"quiz_{attempt.id}_questions"] = [
        question.id for question in questions
    ]

    return redirect("take_quiz", attempt_id=attempt.id)


@login_required
def take_quiz(request, attempt_id):

    attempt = get_object_or_404(
        QuizAttempt,
        id=attempt_id,
        user=request.user
    )

    # Prevent resubmission
    if attempt.completed_at:
        return redirect(
            "quiz_result",
            attempt_id=attempt.id
        )

    # Retrieve randomized question IDs
    session_key = f"quiz_{attempt.id}_questions"
    question_ids = request.session.get(session_key)

    if not question_ids:
        messages.error(
            request,
            "Quiz session expired. Please start again."
        )
        return redirect("quiz_list")

    # Fetch only questions belonging to this quiz
    question_map = {
        question.id: question
        for question in Question.objects.filter(
            quiz=attempt.quiz,
            id__in=question_ids
        ).prefetch_related("options")
    }

    # Restore original randomized order
    questions = [
        question_map[qid]
        for qid in question_ids
        if qid in question_map
    ]

    if len(questions) != len(question_ids):
        messages.error(
            request,
            "Some quiz questions are no longer available."
        )
        return redirect("quiz_list")

    # Calculate server-side remaining time
    allowed_seconds = attempt.quiz.duration_minutes * 60

    elapsed_seconds = (
        timezone.now() - attempt.started_at
    ).total_seconds()

    time_expired = elapsed_seconds > allowed_seconds + 15

    if request.method == "POST":

        with transaction.atomic():
            # Re-fetch the attempt inside the transaction so a repeated
            # submission cannot create a second set of answers.
            attempt = QuizAttempt.objects.select_for_update().get(
                id=attempt_id,
                user=request.user
            )
            if attempt.completed_at:
                return redirect("quiz_result", attempt_id=attempt.id)

            score = 0
            total_marks = sum(question.marks for question in questions)

            for question in questions:

                selected_id = request.POST.get(
                    f"question_{question.id}"
                )

                selected_option = None

                if selected_id and not time_expired:

                    selected_option = AnswerOption.objects.filter(
                        id=selected_id,
                        question=question
                    ).first()

                is_correct = bool(
                    selected_option
                    and selected_option.is_correct
                )

                if is_correct:
                    score += question.marks

                UserAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_option=selected_option,
                    is_correct=is_correct
                )

            total_questions = len(questions)

            # Percentage is based on marks, not question count. This keeps
            # the result correct if questions carry different marks.
            percentage = (
                (score / total_marks) * 100
                if total_marks else 0
            )

            attempt.score = score
            attempt.total_questions = total_questions
            attempt.percentage = round(percentage, 2)

            attempt.passed = (
                percentage >= attempt.quiz.pass_percentage
            )

            attempt.completed_at = timezone.now()

            attempt.save()

        request.session.pop(session_key, None)

        if time_expired:
            messages.warning(
                request,
                "Time expired. Your late submission received no marks."
            )

        return redirect(
            "quiz_result",
            attempt_id=attempt.id
        )

    remaining_seconds = max(
        0,
        int(allowed_seconds - elapsed_seconds)
    )

    return render(
        request,
        "quiz/take_quiz.html",
        {
            "attempt": attempt,
            "questions": questions,
            "remaining_seconds": remaining_seconds,
        }
    )


@login_required
def quiz_result(request, attempt_id):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("quiz", "quiz__category"),
        id=attempt_id,
        user=request.user
    )

    if not attempt.completed_at:
        return redirect("take_quiz", attempt_id=attempt.id)

    answers = attempt.answers.select_related(
        "question",
        "selected_option"
    ).prefetch_related("question__options")

    correct_count = attempt.answers.filter(
        is_correct=True
    ).count()
    total_marks = sum(answer.question.marks for answer in answers)

    return render(request, "quiz/result.html", {
        "attempt": attempt,
        "answers": answers,
        "correct_count": correct_count,
        "incorrect_count": attempt.total_questions - correct_count,
        "total_marks": total_marks,
    })