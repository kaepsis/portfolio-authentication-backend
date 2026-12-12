from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.api.auth_router import router as auth_router
from app.api.users_router import router as users_router
from app.db.database import Database
from app.services.email_service import EmailService
from app.services.login_attempt_service import LoginAttemptService
from app.services.token_service import TokenService
from app.services.user_service import UserService
from app.utils.log_filters import install_access_log_redaction

LANDING_PAGE = Path(__file__).parent / "app" / "web" / "landing.html"


class PFAuthentication:
    def __init__(
        self, title: str = "Portfolio | Authentication", db: Database | None = None
    ) -> None:
        install_access_log_redaction()
        self.api = FastAPI(title=title)
        self.db = db or Database()
        self.user_service = UserService(db=self.db)
        self.token_service = TokenService(db=self.db)
        self.login_attempt_service = LoginAttemptService(db=self.db)
        self.email_service = EmailService()
        self.api.state.user_service = self.user_service
        self.api.state.token_service = self.token_service
        self.api.state.login_attempt_service = self.login_attempt_service
        self.api.state.email_service = self.email_service
        self._register_landing_page()
        self._register_healthcheck()

    def _register_landing_page(self) -> None:
        landing_html = LANDING_PAGE.read_text(encoding="utf-8")

        @self.api.get("/", response_class=HTMLResponse, include_in_schema=False)
        def landing() -> str:
            return landing_html

    def _register_healthcheck(self) -> None:
        @self.api.get("/health")
        def health() -> dict[str, str]:
            return {"status": "ok"}

        self.api.include_router(users_router)
        self.api.include_router(auth_router)


app = PFAuthentication().api
