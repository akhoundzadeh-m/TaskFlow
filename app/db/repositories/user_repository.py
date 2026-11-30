from app.db.models import User

from sqlalchemy import select
from sqlalchemy.orm import Session

class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session


    def get_by_telegram_id(self, telegram_id: int) -> User | None:
        statement = select(User).where(User.telegram_id == telegram_id)
        return self.session.scalar(statement)


    def create(
            self,
            telegram_id: int,
            username: str | None = None
    ) -> User:
        user = User(
            telegram_id=telegram_id,
            username=username
        )
        self.session.add(user)
        self.session.flush()
        return user


    def update(
            self,
            telegram_id: int,
            username: str | None
    ) -> User | None:
        user = self.get_by_telegram_id(telegram_id)

        if user is None:
            return None

        user.username = username
        self.session.flush()
        return user


    def update_timezone(
            self,
            telegram_id: int,
            timezone: str
    ) -> bool:
        user = self.get_by_telegram_id(telegram_id)

        if user is None:
            return False

        user.timezone = timezone
        self.session.flush()
        return True


    def delete(self, telegram_id: int) -> bool:
        user = self.get_by_telegram_id(telegram_id)

        if user is None:
            return False
        
        self.session.delete(user)
        self.session.flush()
        return True