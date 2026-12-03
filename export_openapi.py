import json
from pathlib import Path

from app import app

folder = Path("docs")
folder.mkdir(exist_ok=True)

specification = json.dumps(
    app.openapi(),
    ensure_ascii=False,
    indent=2,
)

(folder / "openapi.json").write_text(
    specification,
    encoding="utf-8",
)

print("Документация сохранена в docs/openapi.json")