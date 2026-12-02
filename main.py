from fastapi import FastAPI
from typing import Dict
from app.db.database import Database

class AdminDashboard:

    def __init__(self, title: str = "Admin Dashboard") -> None:
        self.api = FastAPI(title=title)
        self.db = Database()
        self._register_healthcheck()

    def _register_healthcheck(self) -> None:
        @self.api.get("/health")
        def health() -> Dict[str, str]:
            return { "status": "ok" }

app = AdminDashboard().api