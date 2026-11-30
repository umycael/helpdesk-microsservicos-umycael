from sqlalchemy.orm import DeclarativeBase

from app.database import Banco


class Base(DeclarativeBase):
    pass


banco = Banco("usuarios", Base)
get_db = banco.get_db
