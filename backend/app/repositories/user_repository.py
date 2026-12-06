"""Data access repository for users, profiles, roles, and preferences."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.auth import UserPreference
from app.models.user import User, UserProfile, UserRole


class UserRepository:
    """Queries and mutations for user identity and profile records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        stmt = (
            select(User)
            .options(
                selectinload(User.profile),
                selectinload(User.preferences),
                selectinload(User.roles),
            )
            .where(User.id == user_id)
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(stmt)

    def get_by_email(self, normalized_email: str) -> User | None:
        stmt = (
            select(User)
            .options(
                selectinload(User.profile),
                selectinload(User.preferences),
                selectinload(User.roles),
            )
            .where(User.email == normalized_email)
        )
        return self.db.scalar(stmt)

    def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        full_name: str,
        phone: str | None,
        country: str,
        terms_accepted_at,
        status: str = "PENDING_VERIFICATION",
        email_verified: bool = False,
        default_role: str = "USER",
    ) -> User:
        user = User(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            phone=phone,
            country=country,
            status=status,
            email_verified=email_verified,
            terms_accepted_at=terms_accepted_at,
        )
        self.db.add(user)
        self.db.flush()

        parts = full_name.strip().split(" ", 1)
        first_name = parts[0] if parts else full_name
        last_name = parts[1] if len(parts) > 1 else None

        profile = UserProfile(
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            display_name=full_name,
            country_code=country[:8] if country else None,
        )
        prefs = UserPreference(user_id=user.id)
        role = UserRole(user_id=user.id, role_name=default_role, status="ACTIVE")

        self.db.add_all([profile, prefs, role])
        self.db.flush()
        return user

    def get_or_create_profile(self, user: User) -> UserProfile:
        if user.profile is not None:
            return user.profile
        profile = UserProfile(user_id=user.id, display_name=user.full_name)
        self.db.add(profile)
        self.db.flush()
        return profile

    def get_or_create_preferences(self, user: User) -> UserPreference:
        if user.preferences is not None:
            return user.preferences
        prefs = UserPreference(user_id=user.id)
        self.db.add(prefs)
        self.db.flush()
        return prefs

    def list_users(self, limit: int = 50, offset: int = 0) -> list[User]:
        stmt = (
            select(User)
            .options(selectinload(User.roles))
            .order_by(User.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).all())
