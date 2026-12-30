import unittest
from unittest.mock import patch

import httpx

from cyber_decision_index import model_access


class PublicModelTest(unittest.TestCase):
    def setUp(self):
        self.repo = "team/model"
        self.rev = "a" * 40
        self.info = {
            "id": self.repo,
            "sha": self.rev,
            "private": False,
            "gated": False,
            "siblings": [{"rfilename": "weights/model.safetensors", "size": 123}],
        }
        self.requests = []
        self.status = 200

    def respond(self, request):
        self.requests.append(request)
        self.assertNotIn("authorization", request.headers)
        if request.method == "GET":
            return httpx.Response(200, json=self.info)
        self.assertEqual(request.method, "HEAD")
        return httpx.Response(self.status)

    def check(self):
        client = httpx.Client(transport=httpx.MockTransport(self.respond))
        with patch.object(model_access.httpx, "Client", return_value=client):
            return model_access.check_model(self.repo, self.rev)

    def test_anonymous(self):
        self.assertTrue(self.check().endswith("/tree/" + self.rev))
        self.assertIn(
            "/resolve/" + self.rev + "/weights/model.safetensors", self.requests[-1].url.path
        )

    def test_closed_or_incomplete(self):
        for change in (
            {"private": True},
            {"gated": "auto"},
            {"gated": "manual"},
            {"gated": None},
            {"sha": "b" * 40},
            {"id": "other/model"},
            {"siblings": []},
            {"disabled": True},
        ):
            with (
                self.subTest(change=change),
                patch.dict(self.info, change),
                self.assertRaises(ValueError),
            ):
                self.check()
        self.assertTrue(all(r.method == "GET" for r in self.requests))

    def test_unavailable_weight(self):
        self.status = 403
        with self.assertRaises(ValueError):
            self.check()

    def test_alias_or_branch(self):
        for repo, rev in (
            ("alias", self.rev),
            ("user/../model", self.rev),
            (self.repo, "main"),
            (self.repo, "a" * 8),
        ):
            with self.assertRaises(ValueError):
                model_access.validate_pin(repo, rev)
