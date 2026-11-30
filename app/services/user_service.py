from app.config import logger

from app.db.database import SessionFactory
from app.db.repositories.user_repository import UserRepository

from app.services.validators import validate_timezone

def register_user(
    telegram_id: int,
    username: str | None = None,
) -> None:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)

            if user is None:
                user_repo.create(
                    telegram_id=telegram_id,
                    username=username,
                )
            else:
                user_repo.update(
                    telegram_id=telegram_id,
                    username=username,
                )

    except Exception:
        logger.exception("User registration failed.")
        raise

    else:
        logger.info("User registration completed successfully.")


def is_registered(telegram_id: int) -> int | None:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)

            if user is None:
                return None
            else:
                return user.id
            
    except Exception:
        logger.exception("User registeration check failed.")
        raise

def set_timezone(
        telegram_id: int,
        timezone: str
) -> bool:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)

            timezone = validate_timezone(timezone)

            updated = user_repo.update_timezone(telegram_id, timezone)

    except Exception:
        logger.exception("Timezone update failed.")
        raise

    else:
        if updated:
            logger.info("Timezone update completed successfully.")
        else:
            logger.info("User not found.")

        return updated


def get_timezone(telegram_id: int) -> str:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise ValueError("User not found.")

            return user.timezone

    except Exception:
        logger.exception("Timezone retrieval failed.")
        raise


def delete_account(telegram_id: int) -> bool:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            deleted = user_repo.delete(telegram_id)

    except Exception:
        logger.exception("User deletion failed.")
        raise

    else:
        if deleted:
            logger.info("User deletion completed successfully.")
        else:
            logger.info("User not found.")

        return deleted