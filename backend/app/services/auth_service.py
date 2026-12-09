import logging
import uuid
from datetime import UTC, datetime, timedelta
from time import perf_counter

import jwt
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.models.user import User
from app.repositories.user_repository import UserRepository


logger = logging.getLogger("uvicorn.error")


class AuthError(Exception):
    """Base authentication domain error."""


class EmailAlreadyExistsError(AuthError):
    """Raised when registering an email that already exists."""


class InvalidCredentialsError(AuthError):
    """Raised when email or password verification fails."""


class InvalidTokenError(AuthError):
    """Raised when a JWT is missing, malformed, expired, or has an invalid signature."""


class AuthService:
    _password_hash = PasswordHash.recommended()

    def __init__(self, user_repo: UserRepository, settings: Settings) -> None:
        self.user_repo = user_repo
        self.settings = settings

    @classmethod
    def hash_password(cls, plain_password: str) -> str:
        return cls._password_hash.hash(plain_password)

    @classmethod
    def verify_password(cls, plain_password: str, hashed_password: str) -> bool:
        return cls._password_hash.verify(plain_password, hashed_password)

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    def create_access_token(
        self,
        user_id: uuid.UUID,
        expires_delta: timedelta | None = None,
    ) -> str:
        now = datetime.now(UTC)
        expire = now + (
            expires_delta
            if expires_delta is not None
            else timedelta(minutes=self.settings.jwt_access_token_expire_minutes)
        )
        payload = {
            "sub": str(user_id),
            "iat": now,
            "exp": expire,
            "type": "access",
        }
        return jwt.encode(
            payload,
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm,
        )

    def decode_access_token(self, token: str) -> uuid.UUID:
        try:
            payload = jwt.decode(
                token,
                self.settings.jwt_secret_key,
                algorithms=[self.settings.jwt_algorithm],
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise InvalidTokenError("Invalid or expired authentication token") from exc

        if payload.get("type") != "access":
            raise InvalidTokenError("Invalid token type")

        subject = payload.get("sub")
        try:
            return uuid.UUID(str(subject))
        except ValueError as exc:
            raise InvalidTokenError("Invalid token subject") from exc

    def register_user(self, email: str, password: str) -> User:
        normalized_email = self._normalize_email(email)
        if self.user_repo.get_by_email(normalized_email) is not None:
            raise EmailAlreadyExistsError("An account with this email already exists")

        hashed_password = self.hash_password(password)
        try:
            return self.user_repo.create(email=normalized_email, hashed_password=hashed_password)
        except IntegrityError as exc:
            self.user_repo.db.rollback()
            raise EmailAlreadyExistsError("An account with this email already exists") from exc

    def authenticate_user(self, email: str, password: str) -> tuple[User, str]:
        started = perf_counter()
        normalized_email = self._normalize_email(email)
        user = self.user_repo.get_by_email(normalized_email)
        lookup_done = perf_counter()

        if user is None or not self.verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")
        verification_done = perf_counter()

        access_token = self.create_access_token(user.id)
        token_done = perf_counter()
        logger.info(
            "auth_login_success db_lookup_ms=%.2f password_verify_ms=%.2f "
            "jwt_ms=%.2f total_ms=%.2f",
            (lookup_done - started) * 1000,
            (verification_done - lookup_done) * 1000,
            (token_done - verification_done) * 1000,
            (token_done - started) * 1000,
        )
        return user, access_token