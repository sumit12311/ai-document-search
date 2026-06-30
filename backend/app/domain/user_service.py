from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.security import hash_password, verify_password
from app.infrastructure.models import User, UserRole
from app.schemas.user import UserCreate, UserUpdate


class UserService:
    @staticmethod
    def get_by_id(db: Session, user_id: int) -> User | None:
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_by_email(db: Session, email: str) -> User | None:
        return db.query(User).filter(User.email == email).first()

    @staticmethod
    def get_by_username(db: Session, username: str) -> User | None:
        return db.query(User).filter(User.username == username).first()

    @classmethod
    def create_user(cls, db: Session, user_in: UserCreate) -> User:
        """Create a new user with proper duplicate checks and hashed password."""
        if cls.get_by_email(db, user_in.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email address already exists.",
            )

        if cls.get_by_username(db, user_in.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this username already exists.",
            )

        # Make the very first user created an ADMIN for deployment convenience
        role = UserRole.VIEWER
        if db.query(User).count() == 0:
            role = UserRole.ADMIN

        hashed_pwd = hash_password(user_in.password)
        db_user = User(
            email=user_in.email,
            username=user_in.username,
            hashed_password=hashed_pwd,
            role=role,
            is_active=True,
        )

        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    @classmethod
    def authenticate(
        cls, db: Session, username_or_email: str, password: str
    ) -> User | None:
        """Authenticate user based on either email or username."""
        if "@" in username_or_email:
            user = cls.get_by_email(db, username_or_email)
        else:
            user = cls.get_by_username(db, username_or_email)

        if not user or not user.is_active:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        return user
