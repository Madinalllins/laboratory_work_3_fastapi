import unittest

from fastapi.testclient import TestClient

from starter import app, get_repository
from repository import TicketRepository


class TicketTests(unittest.TestCase):
    def setUp(self):
        repo = TicketRepository()
        app.dependency_overrides[get_repository] = lambda: repo
        self.addCleanup(app.dependency_overrides.clear)
        self.api = TestClient(app)
        self.addCleanup(self.api.close)

    def create(self, **fields):
        data = {"title": "Не открывается отчёт", **fields}
        response = self.api.post("/tickets", json=data)
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_defaults(self):
        ticket = self.create()
        self.assertEqual(ticket["status"], "open")
        self.assertEqual(ticket["priority"], "normal")
        self.assertTrue(ticket["created_at"])
        self.assertEqual(self.api.get("/tickets").json()["page_size"], 5)

    def test_sort_before_paging(self):
        for priority in ("high", "urgent", "low"):
            self.create(priority=priority)
        recent = self.api.get("/tickets").json()["items"]
        self.assertEqual([t["id"] for t in recent], [3, 2, 1])
        page = self.api.get("/tickets?sort_by=priority&order=desc&page=2&page_size=1").json()
        self.assertEqual(page["total"], 3)
        self.assertEqual([t["priority"] for t in page["items"]], ["high"])
        self.create()
        items = self.api.get("/tickets?sort_by=priority&order=asc").json()["items"]
        self.assertEqual([t["priority"] for t in items], ["low", "normal", "high", "urgent"])

    def test_limits(self):
        self.create()
        page = self.api.get("/tickets?page_size=21&page=2").json()
        self.assertEqual(page, {"items": [], "total": 1, "page": 2, "page_size": 20})

    def test_invalid_queries(self):
        for query in ("sort_by=title", "order=up", "page=0", "page_size=-1"):
            self.assertEqual(self.api.get("/tickets?" + query).status_code, 422)

    def test_input(self):
        for data in ({}, {"title": ""}, {"title": "  "}, {"title": "A", "priority": "bad"}):
            self.assertEqual(self.api.post("/tickets", json=data).status_code, 422)

    def test_patch_and_conflict(self):
        ticket = self.create(priority="high")
        patch = {"assignee": "alex", "status": "in_progress"}
        response = self.api.patch("/tickets/1", json=patch)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {**ticket, **patch})
        bad = {"status": "closed", "assignee": "bob", "priority": "low"}
        conflict = self.api.patch("/tickets/1", json=bad)
        self.assertEqual(conflict.status_code, 409)
        self.assertTrue(conflict.json()["detail"])
        self.assertEqual(self.api.get("/tickets/1").json(), response.json())

    def test_transitions(self):
        self.create()
        for state in ("in_progress", "open", "in_progress", "resolved",
                      "in_progress", "resolved", "closed"):
            response = self.api.patch("/tickets/1", json={"status": state})
            self.assertEqual(response.json()["status"], state)
        for state in ("open", "resolved", "in_progress"):
            self.assertEqual(self.api.patch("/tickets/1", json={"status": state}).status_code, 409)

    def test_nullable_fields(self):
        self.create(assignee="alex", description="Ошибка")
        patch = {"assignee": None, "description": None}
        result = self.api.patch("/tickets/1", json=patch).json()
        self.assertIsNone(result["assignee"])
        self.assertIsNone(result["description"])
        for field in ("priority", "status"):
            self.assertEqual(self.api.patch("/tickets/1", json={field: None}).status_code, 422)

    def test_server_fields(self):
        self.create()
        for field in ("title", "created_at", "id"):
            self.assertEqual(self.api.patch("/tickets/1", json={field: "x"}).status_code, 422)

    def test_delete_and_missing(self):
        ticket = self.create()
        deleted = self.api.delete("/tickets/1")
        self.assertEqual((deleted.status_code, deleted.content), (204, b""))
        for response in (self.api.get("/tickets/1"), self.api.delete("/tickets/1"),
                         self.api.patch("/tickets/1", json={"priority": "high"})):
            self.assertEqual(response.status_code, 404)
            self.assertTrue(response.json()["detail"])
        self.assertNotEqual(self.create()["id"], ticket["id"])

    def test_docs(self):
        self.assertEqual(self.api.get("/docs").status_code, 200)
        paths = self.api.get("/openapi.json").json()["paths"]
        self.assertEqual(set(paths["/tickets"]), {"get", "post"})
        self.assertEqual(set(paths["/tickets/{ticket_id}"]), {"get", "patch", "delete"})
