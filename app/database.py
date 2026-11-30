import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


class Banco:
    def __init__(self, nome, base):
        url = os.getenv(f"DATABASE_URL_{nome.upper()}", f"sqlite:///./{nome}.db")
        self.base = base
        self.engine = create_engine(
            url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
        )
        self.sessao = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)

    def get_db(self):
        with self.sessao() as db:
            yield db
