from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from labs.models import Lab, Question, Task

from .models import Classroom, ExerciseAttempt


class ExerciseAttemptAPITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="student",
            password="test-password",
        )
        self.classroom = Classroom.objects.create(
            instructor=self.user,
            class_name="Test class",
            crn=12345,
            description="",
            earned_points=0,
        )
        self.lab = Lab.objects.create(
            classroom=self.classroom,
            title="Test exercise",
            vmid=100,
            max_points=90,
        )
        self.second_lab = Lab.objects.create(
            classroom=self.classroom,
            title="Second exercise",
            vmid=101,
            max_points=10,
        )
        self.first_task = Task.objects.create(
            lab=self.lab,
            title="First task",
            instructions="",
        )
        self.second_task = Task.objects.create(
            lab=self.lab,
            title="Second task",
            instructions="",
        )
        self.first_question = Question.objects.create(
            task=self.first_task,
            label="First answer",
            correct_answer="first",
        )
        self.second_question = Question.objects.create(
            task=self.second_task,
            label="Second answer",
            correct_answer="second",
        )
        self.second_lab_task = Task.objects.create(
            lab=self.second_lab,
            title="Third task",
            instructions="",
        )
        self.second_lab_question = Question.objects.create(
            task=self.second_lab_task,
            label="Third answer",
            correct_answer="third",
        )
        self.client.force_login(self.user)
        self.url = reverse("exercise_attempt_create")
        self.answers = {
            str(self.first_task.pk): {f"q{self.first_question.pk}": "first"},
            str(self.second_task.pk): {f"q{self.second_question.pk}": "second"},
        }

    def submit(self, answers=None, lab=None):
        return self.client.post(
            self.url,
            {
                "lab_id": (self.lab if lab is None else lab).pk,
                "answers": self.answers if answers is None else answers,
            },
            content_type="application/json",
        )

    def test_saves_all_task_answers_as_one_exercise_attempt(self):
        response = self.submit()

        self.assertEqual(response.status_code, 201)
        attempt = ExerciseAttempt.objects.get()
        self.assertEqual(attempt.lab, self.lab)
        self.assertEqual(attempt.user, self.user)
        self.assertEqual(
            attempt.answers,
            {
                str(self.first_task.pk): {str(self.first_question.pk): "first"},
                str(self.second_task.pk): {str(self.second_question.pk): "second"},
            },
        )
        self.assertEqual(
            response.json()["redirect_url"],
            reverse(
                "classroom_detail_exercise_list",
                kwargs={"pk": self.classroom.pk, "crn": self.classroom.crn},
            ),
        )

    def test_each_complete_submission_is_a_separate_attempt(self):
        first = self.submit()
        second = self.submit()

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()["attempts_used"], 2)
        self.assertEqual(ExerciseAttempt.objects.count(), 2)

    def test_answers_are_trimmed_but_remain_case_sensitive(self):
        response = self.submit(answers={
            str(self.first_task.pk): {f"q{self.first_question.pk}": " first "},
            str(self.second_task.pk): {f"q{self.second_question.pk}": "Second"},
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["earned_points"], "45.00")
        self.assertEqual(response.json()["max_points"], 90)
        self.assertEqual(response.json()["score"], "50.00")
        self.assertTrue(
            response.json()["results"][str(self.first_task.pk)][str(self.first_question.pk)]
        )
        self.assertFalse(
            response.json()["results"][str(self.second_task.pk)][str(self.second_question.pk)]
        )
        self.assertEqual(response.json()["classroom_earned_points"], "45.00")
        self.assertEqual(response.json()["classroom_max_points"], 100)
        self.assertEqual(response.json()["classroom_score"], "45.00")

    def test_task_check_reports_incorrect_answers_without_saving_attempt(self):
        url = reverse("task_answer_check", kwargs={"pk": self.first_task.pk})
        response = self.client.post(
            url,
            {"answers": {f"q{self.first_question.pk}": "First"}},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["is_correct"])
        self.assertFalse(
            response.json()["results"][str(self.first_question.pk)]
        )
        self.assertNotIn("correct_answer", response.json())
        self.assertFalse(ExerciseAttempt.objects.exists())

    def test_task_check_accepts_trimmed_correct_answer(self):
        url = reverse("task_answer_check", kwargs={"pk": self.first_task.pk})
        response = self.client.post(
            url,
            {"answers": {f"q{self.first_question.pk}": " first "}},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["is_correct"])
        self.assertTrue(
            response.json()["results"][str(self.first_question.pk)]
        )
        self.assertFalse(ExerciseAttempt.objects.exists())

    def test_task_check_rejects_answers_for_another_task(self):
        url = reverse("task_answer_check", kwargs={"pk": self.first_task.pk})
        response = self.client.post(
            url,
            {"answers": {f"q{self.second_question.pk}": "second"}},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_classroom_score_uses_best_attempt_per_lab(self):
        perfect_attempt = self.submit()
        lower_attempt = self.submit(answers={
            str(self.first_task.pk): {f"q{self.first_question.pk}": "first"},
            str(self.second_task.pk): {f"q{self.second_question.pk}": "Second"},
        })
        second_lab_attempt = self.submit(
            lab=self.second_lab,
            answers={
                str(self.second_lab_task.pk): {
                    f"q{self.second_lab_question.pk}": "third",
                },
            },
        )

        self.assertEqual(perfect_attempt.json()["classroom_earned_points"], "90.00")
        self.assertEqual(lower_attempt.json()["classroom_earned_points"], "90.00")
        self.assertEqual(second_lab_attempt.json()["classroom_earned_points"], "100.00")
        self.assertEqual(second_lab_attempt.json()["classroom_score"], "100.00")
        self.classroom.refresh_from_db()
        self.assertEqual(self.classroom.earned_points, 0)

    def test_classroom_max_points_sums_each_labs_maximum(self):
        self.assertEqual(self.classroom.max_points, 100)

        self.second_lab.max_points = 25
        self.second_lab.save(update_fields=["max_points"])

        classroom = Classroom.objects.get(pk=self.classroom.pk)
        self.assertEqual(classroom.max_points, 115)

    def test_classroom_score_is_scoped_to_the_current_student(self):
        other_user = get_user_model().objects.create_user(
            username="other-student",
            password="test-password",
        )
        self.client.force_login(other_user)
        response = self.submit(answers={
            str(self.first_task.pk): {f"q{self.first_question.pk}": "first"},
            str(self.second_task.pk): {f"q{self.second_question.pk}": "Second"},
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["classroom_earned_points"], "45.00")
        self.assertEqual(ExerciseAttempt.objects.filter(user=other_user).count(), 1)

    def test_classroom_page_shows_current_students_exercise_score(self):
        self.submit()
        self.submit(answers={
            str(self.first_task.pk): {f"q{self.first_question.pk}": "first"},
            str(self.second_task.pk): {f"q{self.second_question.pk}": "Second"},
        })

        response = self.client.get(
            reverse(
                "classroom_detail_exercise_list",
                kwargs={"pk": self.classroom.pk, "crn": self.classroom.crn},
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your classroom score:")
        classroom = response.context["classroom"]
        self.assertEqual(classroom.student_earned_points, Decimal("90.00"))
        self.assertEqual(classroom.student_score, Decimal("90.00"))
        labs = {lab.pk: lab for lab in response.context["labs"]}
        self.assertEqual(
            labs[self.lab.pk].best_attempt.earned_points,
            Decimal("90.00"),
        )
        self.assertIsNone(labs[self.second_lab.pk].best_attempt)
        self.assertContains(response, "100.00%")
        self.assertContains(response, "Not attempted")

    def test_unconfigured_correct_answer_never_awards_credit(self):
        self.second_question.correct_answer = ""
        self.second_question.save(update_fields=["correct_answer"])

        response = self.submit(answers={
            str(self.first_task.pk): {f"q{self.first_question.pk}": "first"},
            str(self.second_task.pk): {f"q{self.second_question.pk}": ""},
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["earned_points"], "45.00")
        self.assertFalse(
            response.json()["results"][str(self.second_task.pk)][str(self.second_question.pk)]
        )

    def test_every_task_in_the_lab_must_be_submitted_together(self):
        response = self.submit(answers={
            str(self.first_task.pk): {f"q{self.first_question.pk}": "first"},
        })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(ExerciseAttempt.objects.exists())

    def test_attempt_limit_is_enforced_per_lab_and_student(self):
        self.lab.max_attempts = 1
        self.lab.save(update_fields=["max_attempts"])

        self.assertEqual(self.submit().status_code, 201)
        response = self.submit()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(ExerciseAttempt.objects.count(), 1)

    def test_lab_detail_reports_this_students_attempt_count(self):
        self.submit()

        response = self.client.get(
            reverse("api_lab_detail", kwargs={"pk": self.lab.pk}),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["attempts_used"], 1)
        self.assertIsNone(response.json()["max_attempts"])
        self.assertNotIn(
            "correct_answer",
            response.json()["tasks"][0]["questions"][0],
        )
