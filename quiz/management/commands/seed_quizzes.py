
from django.core.management.base import BaseCommand
from django.db import transaction

from quiz.models import Category, Quiz, Question, AnswerOption


QUIZ_DATA = {
    "HTML": {
        "Beginner": [
            (
                "What does HTML stand for?",
                "HTML stands for HyperText Markup Language.",
                ["HyperText Markup Language", "HighText Machine Language",
                 "Hyper Transfer Markup Language", "Home Tool Markup Language"],
                0
            ),
            (
                "Which tag creates a hyperlink?",
                "The anchor tag creates hyperlinks.",
                ["<link>", "<a>", "<href>", "<url>"],
                1
            ),
        ],
        "Intermediate": [
            (
                "Which HTML element is used for navigation links?",
                "The nav element represents a navigation section.",
                ["<nav>", "<section>", "<aside>", "<footer>"],
                0
            ),
            (
                "Which attribute provides alternative text for an image?",
                "The alt attribute describes an image.",
                ["src", "title", "alt", "href"],
                2
            ),
        ],
        "Advanced": [
            (
                "Which attribute makes a form field mandatory?",
                "The required attribute prevents submission without a value.",
                ["validate", "required", "mandatory", "checked"],
                1
            ),
            (
                "Which element is used to embed another webpage?",
                "The iframe element embeds another browsing context.",
                ["<embed-page>", "<frame>", "<iframe>", "<object-page>"],
                2
            ),
        ],
    },

    "CSS": {
        "Beginner": [
            (
                "What does CSS stand for?",
                "CSS means Cascading Style Sheets.",
                ["Creative Style System", "Cascading Style Sheets",
                 "Computer Style Sheets", "Colorful Style Syntax"],
                1
            ),
            (
                "Which property changes text color?",
                "The color property controls text color.",
                ["font-style", "background", "color", "text-size"],
                2
            ),
        ],
        "Intermediate": [
            (
                "Which CSS layout system is one-dimensional?",
                "Flexbox is designed primarily for one-dimensional layouts.",
                ["CSS Grid", "Flexbox", "Float", "Position"],
                1
            ),
            (
                "Which selector targets an element with id='header'?",
                "An ID selector begins with the # symbol.",
                [".header", "#header", "*header", "header#"],
                1
            ),
        ],
        "Advanced": [
            (
                "Which property controls stacking order of positioned elements?",
                "z-index determines the stacking order.",
                ["display", "overflow", "z-index", "visibility"],
                2
            ),
            (
                "What does box-sizing: border-box do?",
                "It includes padding and border within the declared dimensions.",
                ["Removes padding", "Includes padding and border in width and height",
                 "Adds margin automatically", "Changes element positioning"],
                1
            ),
        ],
    },

    "JavaScript": {
        "Beginner": [
            (
                "Which keyword declares a block-scoped variable?",
                "let declares a block-scoped variable.",
                ["var", "let", "define", "int"],
                1
            ),
            (
                "Which method displays a message in the browser console?",
                "console.log() writes a message to the browser console.",
                ["print()", "display()", "console.log()", "message()"],
                2
            ),
        ],
        "Intermediate": [
            (
                "Which method adds an element to the end of an array?",
                "push() appends an item to an array.",
                ["pop()", "push()", "shift()", "slice()"],
                1
            ),
            (
                "Which operator checks both value and type equality?",
                "The strict equality operator is ===.",
                ["=", "==", "===", "!="],
                2
            ),
        ],
        "Advanced": [
            (
                "What does Promise.all() do?",
                "It fulfills when all input promises fulfill, or rejects when one rejects.",
                ["Runs only one promise", "Waits for all promises to settle successfully",
                 "Combines promises and rejects if one rejects",
                 "Cancels all promises"],
                2
            ),
            (
                "Which method converts JSON text into a JavaScript value?",
                "JSON.parse() parses JSON text.",
                ["JSON.stringify()", "JSON.parse()", "JSON.convert()", "JSON.object()"],
                1
            ),
        ],
    },

    "Python": {
        "Beginner": [
            (
                "Which symbol is used for comments in Python?",
                "A hash symbol starts a single-line comment.",
                ["//", "#", "/*", "--"],
                1
            ),
            (
                "Which data type stores True or False?",
                "The bool type represents Boolean values.",
                ["int", "str", "bool", "list"],
                2
            ),
        ],
        "Intermediate": [
            (
                "Which keyword defines a function?",
                "The def keyword defines a function.",
                ["function", "fun", "def", "lambda"],
                2
            ),
            (
                "Which collection stores unique elements?",
                "A set stores unique elements.",
                ["list", "tuple", "set", "string"],
                2
            ),
        ],
        "Advanced": [
            (
                "Which Python feature allows a class to inherit from another class?",
                "Inheritance allows a class to reuse another class's behavior.",
                ["Encapsulation", "Inheritance", "Iteration", "Casting"],
                1
            ),
            (
                "What does a Python generator commonly use to produce values?",
                "The yield keyword produces values from a generator.",
                ["return only", "yield", "break", "continue"],
                1
            ),
        ],
    },

    "Django": {
        "Beginner": [
            (
                "Which command starts the Django development server?",
                "runserver starts Django's development server.",
                ["python manage.py start", "python manage.py runserver",
                 "django server", "python run"],
                1
            ),
            (
                "Which file normally contains Django models?",
                "models.py contains model definitions.",
                ["views.py", "urls.py", "models.py", "admin.py"],
                2
            ),
        ],
        "Intermediate": [
            (
                "Which Django feature handles database queries using Python objects?",
                "The Django ORM maps Python models to database operations.",
                ["Template Engine", "Django ORM", "Middleware", "URL Resolver"],
                1
            ),
            (
                "Which decorator restricts a view to authenticated users?",
                "login_required protects views from unauthenticated access.",
                ["staff_required", "login_required", "csrf_exempt", "admin_only"],
                1
            ),
        ],
        "Advanced": [
            (
                "What is the purpose of select_related()?",
                "It uses SQL joins to retrieve related single-valued objects efficiently.",
                ["Delete related objects", "Optimize foreign-key and one-to-one retrieval",
                 "Create database tables", "Cache HTML templates"],
                1
            ),
            (
                "Which Django mechanism helps prevent cross-site request forgery?",
                "Django provides CSRF middleware and CSRF tokens.",
                ["SQL escaping only", "CSRF protection", "URL routing", "Static files"],
                1
            ),
        ],
    },

    "General Knowledge": {
        "Beginner": [
            (
                "What is the capital of India?",
                "New Delhi is the capital of India.",
                ["Mumbai", "New Delhi", "Kolkata", "Chennai"],
                1
            ),
            (
                "Which planet is known as the Red Planet?",
                "Mars appears reddish due to iron oxide on its surface.",
                ["Venus", "Jupiter", "Mars", "Saturn"],
                2
            ),
        ],
        "Intermediate": [
            (
                "Which is the largest ocean on Earth?",
                "The Pacific Ocean is the largest ocean.",
                ["Atlantic", "Indian", "Arctic", "Pacific"],
                3
            ),
            (
                "Who wrote India's national anthem?",
                "Rabindranath Tagore wrote Jana Gana Mana.",
                ["Mahatma Gandhi", "Rabindranath Tagore",
                 "Bankim Chandra Chatterjee", "Sarojini Naidu"],
                1
            ),
        ],
        "Advanced": [
            (
                "Which organization publishes the Human Development Report?",
                "The United Nations Development Programme publishes this report.",
                ["UNESCO", "UNDP", "WHO", "WTO"],
                1
            ),
            (
                "What is the SI unit of electric capacitance?",
                "The farad is the SI unit of capacitance.",
                ["Henry", "Tesla", "Farad", "Weber"],
                2
            ),
        ],
    },
}


class Command(BaseCommand):
    help = "Automatically populate QuizMaster with sample quizzes and questions."

    @transaction.atomic
    def handle(self, *args, **options):

        category_count = 0
        quiz_count = 0
        question_count = 0
        option_count = 0

        for category_name, difficulties in QUIZ_DATA.items():

            category, created = Category.objects.get_or_create(
                name=category_name,
                defaults={
                    "description": f"Practice and test your {category_name} knowledge."
                }
            )

            if created:
                category_count += 1

            for difficulty, question_data in difficulties.items():

                title = f"{category_name} - {difficulty} Quiz"

                quiz, created = Quiz.objects.update_or_create(
                    category=category,
                    title=title,
                    defaults={
                        "description": (
                            f"Test your {category_name} skills at "
                            f"{difficulty} level."
                        ),
                        "difficulty": difficulty,
                        "duration_minutes": 5,
                        "pass_percentage": 40,
                        "is_active": True,
                    }
                )

                if created:
                    quiz_count += 1

                for question_text, explanation, options, correct_index in question_data:

                    question, created = Question.objects.get_or_create(
                        quiz=quiz,
                        text=question_text,
                        defaults={
                            "explanation": explanation,
                            "marks": 1,
                        }
                    )

                    if created:
                        question_count += 1

                    question.explanation = explanation
                    question.marks = 1
                    question.save()

                    for index, option_text in enumerate(options):

                        option, created = AnswerOption.objects.update_or_create(
                            question=question,
                            text=option_text,
                            defaults={
                                "is_correct": index == correct_index
                            }
                        )

                        if created:
                            option_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                "\nQuizMaster question bank created successfully!"
            )
        )

        self.stdout.write(f"New categories: {category_count}")
        self.stdout.write(f"New quizzes: {quiz_count}")
        self.stdout.write(f"New questions: {question_count}")
        self.stdout.write(f"New answer options: {option_count}")
