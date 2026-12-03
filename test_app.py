import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app


class AppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.directory.name) / "test.sqlite"

        self.context = TestClient(create_app(self.database_path))
        self.client = self.context.__enter__()

    def tearDown(self):
        try:
            self.context.__exit__(None, None, None)
        finally:
            self.directory.cleanup()

    def add_item(self, title="Паспорт"):
        response = self.client.post("/items", json={"title": title})
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_empty_list(self):
        response = self.client.get("/items")
        self.assertEqual(
            response.json(),
            {"items": [], "total": 0, "packed": 0},
        )

    def test_add_item(self):
        item = self.add_item("  Паспорт  ")

        self.assertEqual(item["title"], "Паспорт")
        self.assertFalse(item["packed"])

        result = self.client.get("/items").json()
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["id"], item["id"])

    def test_invalid_title(self):
        for title in ["", "   ", "а" * 121, None, 123]:
            with self.subTest(title=title):
                response = self.client.post(
                    "/items",
                    json={"title": title},
                )
                self.assertEqual(response.status_code, 422)

        self.assertEqual(self.client.get("/items").json()["total"], 0)

    def test_pack_and_unpack(self):
        item = self.add_item()
        path = f"/items/{item['id']}"

        response = self.client.patch(path, json={"packed": True})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["packed"])
        self.assertEqual(self.client.get("/items").json()["packed"], 1)

        self.client.patch(path, json={"packed": False})
        self.assertEqual(self.client.get("/items").json()["packed"], 0)

    def test_invalid_packed_value(self):
        item = self.add_item()
        path = f"/items/{item['id']}"

        for value in ["true", 1, None]:
            with self.subTest(value=value):
                response = self.client.patch(
                    path,
                    json={"packed": value},
                )
                self.assertEqual(response.status_code, 422)

    def test_delete_item(self):
        item = self.add_item()

        response = self.client.delete(f"/items/{item['id']}")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.assertEqual(self.client.get("/items").json()["total"], 0)

    def test_missing_item(self):
        response = self.client.patch(
            "/items/999",
            json={"packed": True},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.delete("/items/999").status_code, 404)

    def test_data_is_saved(self):
        self.add_item("Билет")

        with TestClient(create_app(self.database_path)) as second_client:
            result = second_client.get("/items").json()
            self.assertEqual(result["items"][0]["title"], "Билет")


if __name__ == "__main__":
    unittest.main()