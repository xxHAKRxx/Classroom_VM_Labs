from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase

from .views import WorkspaceView


class WorkspaceViewTests(SimpleTestCase):
    def test_context_contains_the_requested_lab_id(self):
        view = WorkspaceView()
        view.request = RequestFactory().get("/lab/42/attempt")
        view.args = ()
        view.kwargs = {"pk": 42}
        view.auth = {"ticket": "test-ticket", "username": "student"}

        with patch("labs.views.proxmox.list_vms", return_value=[]):
            context = view.get_context_data()

        self.assertEqual(context["initial_lab_id"], 42)
