import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class NewItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(strict=True, min_length=1, max_length=120)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Название не должно состоять из пробелов")
        return value


class PackedUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    packed: StrictBool


class Item(BaseModel):
    id: int
    title: str
    packed: bool


class ItemList(BaseModel):
    items: list[Item]
    total: int
    packed: int


def create_app(database_path=None):
    database_path = Path(
        database_path or os.getenv("DB_PATH", "data/packing.sqlite")
    )

    @contextmanager
    def database():
        connection = sqlite3.connect(database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @asynccontextmanager
    async def lifespan(application):
        database_path.parent.mkdir(parents=True, exist_ok=True)

        with database() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    packed INTEGER NOT NULL DEFAULT 0
                        CHECK (packed IN (0, 1))
                )
            """)

        yield

    application = FastAPI(
        title="Сборы в поездку",
        description="Список вещей и отметки об упаковке",
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_private_network=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    def as_item(row):
        return {
            "id": row["id"],
            "title": row["title"],
            "packed": bool(row["packed"]),
        }

    @application.get("/health", tags=["Проверка"])
    def health():
        with database() as db:
            db.execute("SELECT 1")
        return {"status": "ok"}

    @application.get("/items", response_model=ItemList, tags=["Вещи"])
    def list_items():
        with database() as db:
            rows = db.execute("SELECT * FROM items ORDER BY id").fetchall()

        items = [as_item(row) for row in rows]

        return {
            "items": items,
            "total": len(items),
            "packed": sum(item["packed"] for item in items),
        }

    @application.post(
        "/items",
        status_code=201,
        response_model=Item,
        tags=["Вещи"],
    )
    def add_item(body: NewItem):
        with database() as db:
            cursor = db.execute(
                "INSERT INTO items (title) VALUES (?)",
                (body.title,),
            )
            row = db.execute(
                "SELECT * FROM items WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()

        return as_item(row)

    @application.patch(
        "/items/{item_id}",
        response_model=Item,
        tags=["Вещи"],
    )
    def update_item(item_id: int, body: PackedUpdate):
        with database() as db:
            cursor = db.execute(
                "UPDATE items SET packed = ? WHERE id = ?",
                (int(body.packed), item_id),
            )

            if cursor.rowcount == 0:
                raise HTTPException(404, "Вещь не найдена")

            row = db.execute(
                "SELECT * FROM items WHERE id = ?",
                (item_id,),
            ).fetchone()

        return as_item(row)

    @application.delete(
        "/items/{item_id}",
        status_code=204,
        tags=["Вещи"],
    )
    def delete_item(item_id: int):
        with database() as db:
            cursor = db.execute(
                "DELETE FROM items WHERE id = ?",
                (item_id,),
            )

            if cursor.rowcount == 0:
                raise HTTPException(404, "Вещь не найдена")

        return Response(status_code=204)

    return application


app = create_app()