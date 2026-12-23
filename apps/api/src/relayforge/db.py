from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from relayforge.config import get_settings
from relayforge.errors import AppError

settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def apply_rls_context(
    session: Session,
    *,
    user_id: UUID | None = None,
    organization_id: UUID | None = None,
) -> None:
    session.execute(
        text("SELECT set_config('app.current_user_id', :value, true)"),
        {"value": str(user_id) if user_id else ""},
    )
    session.execute(
        text("SELECT set_config('app.current_organization_id', :value, true)"),
        {"value": str(organization_id) if organization_id else ""},
    )


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        session.begin()
        apply_rls_context(session)
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        session.begin()
        apply_rls_context(session)
        yield session
        if session.is_active:
            session.commit()
    except AppError:
        if session.is_active:
            session.commit()
        raise
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
