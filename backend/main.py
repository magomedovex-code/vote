from database import get_db, Base, engine, User, UserSession, Polls, Options, Vote
from schema import (
    UserCreate, UserLogin, UserOut, PollCreate, PollUpdate, PollOut, OptionOut,
    VoteCreate, VoterOut, ResultItem, ResultsOut, Category, SortBy,
)
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Response, Cookie, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from passlib.context import CryptContext
from datetime import datetime, timedelta
import uuid

# sozdaet tablici v BD po modeliam (esli ih eshe net). Pri starte prilozhenia
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Golosovalka")

# CORS - front na drugom porte (5500), a cookie nuzhni -> "*" nelzia, pishem adresa
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# shtuka kotoraia heshiruet paroli cherez bcrypt
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

SESSION_HOURS = 24   # skolko zhivet sessia


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError):
    """oshibki 422 tozhe otdaem kak {"detail": "tekst"}, chtobi front pokazal ih v .error"""
    messages = []
    for err in exc.errors():
        field = ".".join(str(p) for p in err["loc"] if p not in ("body", "query", "path"))
        msg = err["msg"].replace("Value error, ", "")
        messages.append(f"{field}: {msg}" if field else msg)
    return JSONResponse(status_code=422, content={"detail": "; ".join(messages)})


#============================= HELPERS =============================#

def get_current_user_optional(
    session_id: Optional[str] = Cookie(default=None, alias="session_id"),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Kak get_current_user, no bez 401: net logina -> None (dlia publichnih routov)"""
    if not session_id:
        return None
    sess = db.get(UserSession, session_id)
    if not sess:
        return None
    if sess.expires_at < datetime.now():   # sessia sgorela
        db.delete(sess)
        db.commit()
        return None
    return sess.user


def get_current_user(user: Optional[User] = Depends(get_current_user_optional)) -> User:
    """Zavisimost: Depends(get_current_user). Net logina -> 401"""
    if user is None:
        raise HTTPException(401, "Нужно войти в аккаунт")
    return user


def check_expired(poll: Polls, db: Session):
    """esli closes_at uzhe proshlo -> zakrivaem opros"""
    if not poll.is_closed and poll.closes_at and poll.closes_at <= datetime.now():
        poll.is_closed = True
        db.commit()


def get_poll_or_404(poll_id: int, db: Session) -> Polls:
    """ishem opros, net -> 404. Srazu proveriaem taimer"""
    poll = db.get(Polls, poll_id)
    if not poll:
        raise HTTPException(404, "Опрос не найден")
    check_expired(poll, db)
    return poll


def check_owner(poll: Polls, user: User):
    """menat mozhet tolko vladelec ili admin, inache 403"""
    if poll.owner_id != user.id and user.role != "admin":
        raise HTTPException(403, "Это не ваш опрос")


def my_votes(poll: Polls, user: Optional[User]) -> List[int]:
    """id variantov, za kotorie golosoval user (bez logina -> [])"""
    if user is None:
        return []
    return [v.option_id for v in poll.votes if v.user_id == user.id]


def count_voters(poll: Polls) -> int:
    """skolko chelovek progolosovalo (pri multiple_choice odin chelovek = odin)"""
    return len({v.user_id for v in poll.votes})


def can_see_results(poll: Polls, user: Optional[User]) -> bool:
    """rezultati vidni: esli ne skriti / opros zakrit / ia avtor (admin) / ia uzhe golosoval"""
    if not poll.hide_results or poll.is_closed:
        return True
    if user is None:
        return False
    if user.id == poll.owner_id or user.role == "admin":
        return True
    return len(my_votes(poll, user)) > 0


def option_stats(poll: Polls):
    """[(variant, golosov, procent), ...]"""
    total = count_voters(poll)
    stats = []
    for opt in poll.options:
        n = len(opt.votes)
        percent = round(n / total * 100, 1) if total else 0.0
        stats.append((opt, n, percent))
    return stats


def poll_to_out(poll: Polls, user: Optional[User]) -> PollOut:
    """sobiraem PollOut (total_votes, my_votes, procenti - schitaem sami)"""
    visible = can_see_results(poll, user)
    options = [
        OptionOut(id=opt.id, text=opt.text,
                  votes=n if visible else None,
                  percent=p if visible else None)
        for opt, n, p in option_stats(poll)
    ]
    return PollOut(
        id=poll.id,
        question=poll.question,
        description=poll.description,
        category=poll.category,
        owner_id=poll.owner_id,
        owner_name=poll.owner_name,
        multiple_choice=poll.multiple_choice,
        is_anonymous=poll.is_anonymous,
        hide_results=poll.hide_results,
        is_closed=poll.is_closed,
        closes_at=poll.closes_at,
        created_at=poll.created_at,
        total_votes=count_voters(poll),
        my_votes=my_votes(poll, user),
        options=options,
    )


#============================= AUTH =============================#

@app.post("/auth/register", response_model=UserOut, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    # proveriaem chto email ne zaniat
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(400, "Этот email уже занят")

    user = User(
        name=data.name.strip(),
        email=data.email.lower(),
        password_hash=pwd.hash(data.password),   # heshiruem parol
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=UserOut)
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()

    # odna oshibka i dlia "net takogo email" i dlia "ne tot parol" - tak bezopasnee
    if not user or not pwd.verify(data.password, user.password_hash):
        raise HTTPException(401, "Неверный email или пароль")

    # sozdaem sessiu
    sess = UserSession(
        id=uuid.uuid4().hex,                                          # sluchainiy id
        user_id=user.id,
        expires_at=datetime.now() + timedelta(hours=SESSION_HOURS),
    )
    db.add(sess)
    db.commit()

    # stavim cookie v brauzer
    response.set_cookie(
        key="session_id",
        value=sess.id,
        httponly=True,                       # JS ne mozhet prochitat cookie
        samesite="lax",
        max_age=SESSION_HOURS * 60 * 60,     # v sekundah
    )
    return user


@app.post("/auth/logout")
def logout(
    response: Response,
    session_id: Optional[str] = Cookie(default=None, alias="session_id"),
    db: Session = Depends(get_db),
):
    # udaliaem sessiu iz BD (esli ona est)
    if session_id:
        sess = db.get(UserSession, session_id)
        if sess:
            db.delete(sess)
            db.commit()
    response.delete_cookie("session_id")   # i stiraem cookie
    return {"detail": "Вы вышли из аккаунта"}


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


#============================= POLLS =============================#

@app.get("/polls/", response_model=List[PollOut])
def list_polls(
    q: Optional[str] = None,                                   # ?q=igra (poisk po voprosu)
    category: Optional[str] = None,                            # ?category=games
    status: Optional[str] = Query(default=None),               # ?status=open|closed
    sort: SortBy = SortBy.new,                                 # ?sort=new|popular
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    """Vse oprosi (publichno) + filtri"""
    # front shlet category= (pustuiu stroku) dlia "Vse" - eto ne oshibka
    if category and category not in [c.value for c in Category]:
        raise HTTPException(422, "Неизвестная категория")
    if status and status not in ("open", "closed"):
        raise HTTPException(422, "status должен быть open или closed")

    # snachala zakrivaem prosrochennie, chtobi filtr po statusu bil chestnim
    for poll in db.query(Polls).filter(Polls.is_closed == False, Polls.closes_at != None).all():
        check_expired(poll, db)

    query = db.query(Polls)
    if q and q.strip():
        query = query.filter(Polls.question.ilike(f"%{q.strip()}%"))   # %q% = "soderzhit q"
    if category:
        query = query.filter(Polls.category == category)
    if status == "open":
        query = query.filter(Polls.is_closed == False)
    elif status == "closed":
        query = query.filter(Polls.is_closed == True)

    polls = query.order_by(Polls.created_at.desc(), Polls.id.desc()).all()   # snachala novie
    if sort == SortBy.popular:
        polls.sort(key=count_voters, reverse=True)    # sort stabilniy -> pri ravenstve novie vishe

    return [poll_to_out(p, user) for p in polls]


# VAZHNO: /my stoit VISHE chem /{poll_id}, inache FastAPI podumaet chto "my" eto id
@app.get("/polls/my", response_model=List[PollOut])
def my_polls(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Tolko moi oprosi (nuzhen login)"""
    polls = (db.query(Polls).filter(Polls.owner_id == user.id)
             .order_by(Polls.created_at.desc(), Polls.id.desc()).all())
    for p in polls:
        check_expired(p, db)
    return [poll_to_out(p, user) for p in polls]


@app.get("/polls/{poll_id}", response_model=PollOut)
def get_poll(
    poll_id: int,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    """Odin opros po id (publichno, no bez logina my_votes = [])"""
    return poll_to_out(get_poll_or_404(poll_id, db), user)


@app.post("/polls/", response_model=PollOut, status_code=201)
def create_poll(
    data: PollCreate,
    user: User = Depends(get_current_user),   # bez logina -> 401
    db: Session = Depends(get_db),
):
    closes_at = None
    if data.closes_in_hours:
        closes_at = datetime.now() + timedelta(hours=data.closes_in_hours)

    poll = Polls(
        question=data.question.strip(),
        description=(data.description or "").strip() or None,
        category=data.category.value,
        multiple_choice=data.multiple_choice,
        is_anonymous=data.is_anonymous,
        hide_results=data.hide_results,
        closes_at=closes_at,
        owner_id=user.id,
    )
    # varianti: position = poriadok na ekrane 0, 1, 2...
    poll.options = [Options(text=text, position=i) for i, text in enumerate(data.options)]

    db.add(poll)
    db.commit()
    db.refresh(poll)
    return poll_to_out(poll, user)


@app.put("/polls/{poll_id}", response_model=PollOut)
def update_poll(
    poll_id: int,
    data: PollUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    poll = get_poll_or_404(poll_id, db)   # 404
    check_owner(poll, user)               # 403

    # exclude_unset=True -> berem TOLKO te polia, chto prislali
    fields = data.model_dump(exclude_unset=True, mode="json")
    if fields.get("question"):
        poll.question = fields["question"].strip()
    if "description" in fields:
        poll.description = (fields["description"] or "").strip() or None
    if fields.get("category"):
        poll.category = fields["category"]
    if fields.get("closes_in_hours"):
        poll.closes_at = datetime.now() + timedelta(hours=fields["closes_in_hours"])

    db.commit()
    db.refresh(poll)
    return poll_to_out(poll, user)


@app.patch("/polls/{poll_id}/close", response_model=PollOut)
def toggle_close(
    poll_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Pereklichatel: otkrit -> zakrit, i naoborot"""
    poll = get_poll_or_404(poll_id, db)
    check_owner(poll, user)
    poll.is_closed = not poll.is_closed
    # otkrili opros s istekshim taimerom -> ubiraem taimer, inache check_expired srazu zakroet
    if not poll.is_closed and poll.closes_at and poll.closes_at <= datetime.now():
        poll.closes_at = None
    db.commit()
    db.refresh(poll)
    return poll_to_out(poll, user)


@app.delete("/polls/{poll_id}", status_code=204)
def delete_poll(
    poll_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    poll = get_poll_or_404(poll_id, db)
    check_owner(poll, user)
    db.delete(poll)                     # varianti i golosa udaliatsa vmeste s nim (cascade)
    db.commit()
    return Response(status_code=204)    # 204 = uspeh, no bez tela


#============================= VOTES =============================#

@app.post("/polls/{poll_id}/vote", response_model=PollOut, status_code=201)
def vote(
    poll_id: int,
    data: VoteCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    poll = get_poll_or_404(poll_id, db)
    if poll.is_closed:
        raise HTTPException(400, "Опрос закрыт")

    option_ids = list(dict.fromkeys(data.option_ids))   # ubiraem povtori
    if not poll.multiple_choice and len(option_ids) != 1:
        raise HTTPException(400, "В этом опросе можно выбрать только один вариант")

    poll_option_ids = [opt.id for opt in poll.options]
    for oid in option_ids:
        if oid not in poll_option_ids:
            raise HTTPException(400, "Вариант не из этого опроса")

    # odin chelovek - odin golos za opros
    if db.query(Vote).filter(Vote.poll_id == poll.id, Vote.user_id == user.id).first():
        raise HTTPException(409, "Вы уже голосовали в этом опросе")

    for oid in option_ids:
        db.add(Vote(poll_id=poll.id, option_id=oid, user_id=user.id))
    db.commit()
    db.refresh(poll)
    return poll_to_out(poll, user)


@app.delete("/polls/{poll_id}/vote", status_code=204)
def cancel_vote(
    poll_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    poll = get_poll_or_404(poll_id, db)
    if poll.is_closed:
        raise HTTPException(400, "Опрос закрыт")

    votes = db.query(Vote).filter(Vote.poll_id == poll.id, Vote.user_id == user.id).all()
    if not votes:
        raise HTTPException(400, "Вы ещё не голосовали в этом опросе")
    for v in votes:
        db.delete(v)
    db.commit()
    return Response(status_code=204)


@app.get("/polls/{poll_id}/results", response_model=ResultsOut)
def results(
    poll_id: int,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    poll = get_poll_or_404(poll_id, db)
    if not can_see_results(poll, user):
        raise HTTPException(403, "Результаты будут видны после того, как вы проголосуете")

    return ResultsOut(
        poll_id=poll.id,
        total_votes=count_voters(poll),
        results=[ResultItem(option_id=opt.id, option_text=opt.text, votes=n, percent=p)
                 for opt, n, p in option_stats(poll)],
    )


@app.get("/polls/{poll_id}/voters", response_model=List[VoterOut])
def voters(
    poll_id: int,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    poll = get_poll_or_404(poll_id, db)
    if poll.is_anonymous:
        raise HTTPException(403, "Опрос анонимный")
    if not can_see_results(poll, user):
        raise HTTPException(403, "Результаты будут видны после того, как вы проголосуете")

    votes = db.query(Vote).filter(Vote.poll_id == poll.id).order_by(Vote.created_at).all()
    return [VoterOut(user_name=v.user.name, option_text=v.option.text, created_at=v.created_at)
            for v in votes]

# zapusk (iz papki backend/):  uvicorn main:app --reload --port 8080
# docs:                         http://localhost:8080/docs
