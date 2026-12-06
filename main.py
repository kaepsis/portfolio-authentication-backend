from fastapi import FastAPI
from typing import Dict
from app.db.database import Database
from app.services.user_service import UserService
from app.api.users_router import router as users_router
from app.api.auth_router import router as auth_router

class AdminDashboard:

    def __init__(self, title: str = "Admin Dashboard") -> None:
        self.api = FastAPI(title=title)
        self.db = Database()
        self.user_service = UserService(db=self.db)
        self.api.state.user_service = self.user_service
        self._register_healthcheck()

    def _register_healthcheck(self) -> None:
        @self.api.get("/health")
        def health() -> Dict[str, str]:
            return { "status": "ok" }
        self.api.include_router(users_router)
        self.api.include_router(auth_router)

app = AdminDashboard().api