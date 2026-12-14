
from django.contrib import admin
from .models import (
    Profile,
    Category,
    Quiz,
    Question,
    AnswerOption,
    QuizAttempt,
    UserAnswer
)


class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    extra = 4


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "difficulty",
        "duration_minutes",
        "is_active",
    )
    list_filter = ("category", "difficulty", "is_active")
    search_fields = ("title",)
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "quiz", "text")
    list_filter = ("quiz",)
    search_fields = ("text",)
    inlines = [AnswerOptionInline]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "college")


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "quiz",
        "score",
        "percentage",
        "passed",
        "completed_at",
    )
    list_filter = ("passed", "quiz")
    readonly_fields = (
        "user",
        "quiz",
        "score",
        "percentage",
        "completed_at",
    )


@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    list_display = (
        "attempt",
        "question",
        "selected_option",
        "is_correct",
    )
    readonly_fields = (
        "attempt",
        "question",
        "selected_option",
        "is_correct",
    )
