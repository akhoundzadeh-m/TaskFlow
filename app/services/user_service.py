from app.config import logger

from app.db.database import SessionFactory
from app.db.repositories.user_repository import UserRepository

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