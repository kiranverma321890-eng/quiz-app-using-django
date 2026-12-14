from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    AnswerOption,
    Category,
    Profile,
    Question,
    Quiz,
    QuizAttempt,
    UserAnswer,
)


class QuizApplicationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student",
            password="Testpass123!",
            first_name="Test",
            email="student@example.com",
        )
        self.category = Category.objects.create(name="Python")
        self.quiz = Quiz.objects.create(
            title="Python Basics",
            category=self.category,
            duration_minutes=5,
            pass_percentage=50,
        )
        self.question = Question.objects.create(
            quiz=self.quiz,
            text="Which keyword defines a function?",
            marks=1,
        )
        self.correct = AnswerOption.objects.create(
            question=self.question,
            text="def",
            is_correct=True,
        )
        self.wrong = AnswerOption.objects.create(
            question=self.question,
            text="func",
            is_correct=False,
        )

    def login_student(self):
        self.client.login(username="student", password="Testpass123!")

    def start_attempt(self):
        self.client.post(reverse("start_quiz", args=[self.quiz.id]))
        return QuizAttempt.objects.latest("id")

    def test_home_page_loads(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    def test_registration_creates_user_and_profile(self):
        response = self.client.post(reverse("register"), {
            "username": "newstudent",
            "first_name": "New",
            "last_name": "Student",
            "email": "new@example.com",
            "password1": "SafePass123!x",
            "password2": "SafePass123!x",
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(User.objects.filter(username="newstudent").exists())
        self.assertTrue(Profile.objects.filter(user__username="newstudent").exists())

    def test_duplicate_email_is_rejected(self):
        response = self.client.post(reverse("register"), {
            "username": "anotherstudent",
            "first_name": "Another",
            "last_name": "Student",
            "email": "STUDENT@example.com",
            "password1": "SafePass123!x",
            "password2": "SafePass123!x",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="anotherstudent").exists())

    def test_login_works(self):
        response = self.client.post(reverse("login"), {
            "username": "student",
            "password": "Testpass123!",
        })
        self.assertRedirects(response, reverse("dashboard"))

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_student_can_view_quizzes(self):
        self.login_student()
        response = self.client.get(reverse("quiz_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Basics")

    def test_correct_submission_calculates_result(self):
        self.login_student()
        attempt = self.start_attempt()
        response = self.client.post(
            reverse("take_quiz", args=[attempt.id]),
            {f"question_{self.question.id}": str(self.correct.id)},
        )
        self.assertRedirects(response, reverse("quiz_result", args=[attempt.id]))
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.percentage, 100)
        self.assertTrue(attempt.passed)
        self.assertEqual(UserAnswer.objects.filter(attempt=attempt).count(), 1)

    def test_unanswered_question_receives_zero_marks(self):
        self.login_student()
        attempt = self.start_attempt()
        self.client.post(reverse("take_quiz", args=[attempt.id]), {})
        attempt.refresh_from_db()
        answer = UserAnswer.objects.get(attempt=attempt)
        self.assertIsNone(answer.selected_option)
        self.assertFalse(answer.is_correct)
        self.assertEqual(attempt.score, 0)
        self.assertEqual(attempt.percentage, 0)

    def test_percentage_uses_marks_not_question_count(self):
        second = Question.objects.create(
            quiz=self.quiz,
            text="What type is True?",
            marks=3,
        )
        AnswerOption.objects.create(question=second, text="bool", is_correct=True)
        self.login_student()
        attempt = self.start_attempt()
        self.client.post(
            reverse("take_quiz", args=[attempt.id]),
            {f"question_{self.question.id}": str(self.correct.id)},
        )
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.percentage, 25)
        self.assertFalse(attempt.passed)

    def test_attempt_cannot_be_viewed_by_another_student(self):
        attempt = QuizAttempt.objects.create(
            user=self.user,
            quiz=self.quiz,
            total_questions=1,
        )
        other = User.objects.create_user(username="other", password="Otherpass123!")
        self.client.login(username="other", password="Otherpass123!")
        response = self.client.get(reverse("quiz_result", args=[attempt.id]))
        self.assertEqual(response.status_code, 404)

    def test_completed_attempt_cannot_be_submitted_twice(self):
        self.login_student()
        attempt = self.start_attempt()
        url = reverse("take_quiz", args=[attempt.id])
        payload = {f"question_{self.question.id}": str(self.correct.id)}
        self.client.post(url, payload)
        self.client.post(url, {f"question_{self.question.id}": str(self.wrong.id)})
        self.assertEqual(UserAnswer.objects.filter(attempt=attempt).count(), 1)
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 1)

    def test_expired_attempt_receives_no_marks(self):
        self.login_student()
        attempt = self.start_attempt()
        QuizAttempt.objects.filter(pk=attempt.pk).update(
            started_at=timezone.now() - timedelta(minutes=10)
        )
        self.client.post(
            reverse("take_quiz", args=[attempt.id]),
            {f"question_{self.question.id}": str(self.correct.id)},
        )
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)
        self.assertEqual(attempt.percentage, 0)

    def test_profile_page_requires_login(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 302)
