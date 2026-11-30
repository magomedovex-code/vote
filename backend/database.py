from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime

#----------------------------------------------------------------------------------#
# podkluchenie k BD (fail polls.db poiavitsa riadom)
engine = create_engine("sqlite:///./polls.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()   # ot nego nasleduiutsa vse modeli


def get_db():
    """
    Открывает сессию на время запроса и гарантированно закрывает её после.
    Используется как Depends(get_db) в роутах.
    """
    db = SessionLocal()
    try:
        yield db          # сессия живёт, пока выполняется запрос
    finally:
        db.close()        # закрываем всегда, даже при ошибке


class User(Base):
    """Polzovatel: imia, email, hesh parolia, rol (user / admin)"""
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)     # unique - 2 odinakovih email nelzia
    password_hash = Column(String, nullable=False)          # parol NE hranim, tolko hesh !
    role = Column(String, nullable=False, default="user")   # "user" ili "admin"
    created_at = Column(DateTime, default=datetime.now)     # bez () - vizovetsa pri sozdanii

    # user.polls -> [Polls, Polls, ...]
    polls = relationship("Polls", back_populates="owner", cascade="all, delete-orphan")


class UserSession(Base):
    """
    Sessia (vmesto JWT). Pri logine sozdaem zapis, id ukhodit v cookie.
    Nazvali UserSession, a ne Session - inache konflikt s sqlalchemy Session !
    """
    __tablename__ = "sessions"
    id = Column(String, primary_key=True, index=True)                  # uuid4 hex stroka
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)

    user = relationship("User")   # session.user -> User


class Polls(Base):
    """Opros"""
    __tablename__ = "polls"
    id = Column(Integer, primary_key=True, index=True)
    question = Column(String, nullable=False)
    description = Column(String, nullable=True)
    category = Column(String, nullable=False)
    multiple_choice = Column(Boolean, nullable=False, default=False)
    is_anonymous = Column(Boolean, nullable=False, default=True)
    hide_results = Column(Boolean, nullable=False, default=False)
    closes_at = Column(DateTime, nullable=True)
    is_closed = Column(Boolean, nullable=False, default=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    owner = relationship("User", back_populates="polls")
    # poll.options -> [Options, ...] po poriadku position
    options = relationship("Options", back_populates="poll", cascade="all, delete-orphan",
                           order_by="Options.position")
    votes = relationship("Vote", back_populates="poll", cascade="all, delete-orphan")

    @property
    def owner_name(self):
        """imia avtora - nuzhno dlia PollOut (owner_name)"""
        return self.owner.name if self.owner else None


class Options(Base):
    """Variant otveta"""
    __tablename__ = "options"
    id = Column(Integer, primary_key=True, index=True)
    poll_id = Column(Integer, ForeignKey("polls.id", ondelete="CASCADE"), nullable=False)
    text = Column(String, nullable=False)
    position = Column(Integer, nullable=False)    # poriadok na ekrane: 0, 1, 2...

    poll = relationship("Polls", back_populates="options")
    votes = relationship("Vote", back_populates="option", cascade="all, delete-orphan")


class Vote(Base):
    """Golos: kto (user_id) za kakoi variant (option_id) v kakom oprose (poll_id)"""
    __tablename__ = "votes"
    # za odin variant nelzia progolosovat dvazhdi
    __table_args__ = (UniqueConstraint("user_id", "option_id"),)

    id = Column(Integer, primary_key=True, index=True)
    poll_id = Column(Integer, ForeignKey("polls.id", ondelete="CASCADE"), nullable=False)
    option_id = Column(Integer, ForeignKey("options.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    poll = relationship("Polls", back_populates="votes")
    option = relationship("Options", back_populates="votes")
    user = relationship("User")
