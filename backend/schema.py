from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum


class Category(str, Enum):
    """Spisok kategoriy - drugie znachenia Pydantic ne propustit (422)"""
    school = "school"
    games = "games"
    sport = "sport"
    music = "music"
    movies = "movies"
    food = "food"
    other = "other"


class SortBy(str, Enum):
    new = "new"            # snachala novie
    popular = "popular"    # snachala s bolshim chislom golosov


#----------------------------- USERS -----------------------------#

class UserCreate(BaseModel):
    """POST /auth/register"""
    name : str = Field(min_length=2, max_length=50)
    email : EmailStr
    password : str = Field(min_length=6)

class UserLogin(BaseModel):
    """POST /auth/login"""
    email : EmailStr
    password : str

class UserOut(BaseModel):
    """Chto otdaem naruzhu - BEZ parolia !"""
    model_config = ConfigDict(from_attributes=True)
    id : int
    name : str
    email : str
    role : str


#----------------------------- POLLS -----------------------------#

class PollBase(BaseModel):
    """Obshie polia oprosa"""
    question : str = Field(min_length=3, max_length=200)
    description : Optional[str] = None
    category : Category

class PollCreate(PollBase):
    """POST /polls/"""
    options : list[str] = Field(min_length=2, max_length=10)
    multiple_choice : bool = False
    is_anonymous : bool = True
    hide_results : bool = False
    closes_in_hours : Optional[int] = Field(default=None, ge=1, le=168)

    @field_validator("options")
    @classmethod
    def check_options(cls, options):
        """pustie i odinakovie (bez ucheta registra) varianti -> 422"""
        result = []
        seen = set()
        for text in options:
            text = text.strip()
            if not text:
                raise ValueError("Варианты ответа не должны быть пустыми")
            if len(text) > 100:
                raise ValueError("Вариант ответа должен быть не длиннее 100 символов")
            if text.lower() in seen:
                raise ValueError("Варианты ответа не должны повторяться")
            seen.add(text.lower())
            result.append(text)
        return result

class PollUpdate(BaseModel):
    """PUT /polls/{id} - vse neobiazatelnoe, varianti menat nelzia"""
    question : Optional[str] = Field(default=None, min_length=3, max_length=200)
    description : Optional[str] = None
    category : Optional[Category] = None
    closes_in_hours : Optional[int] = Field(default=None, ge=1, le=168)

class OptionOut(BaseModel):
    """Variant vnutri PollOut. votes/percent = None, esli rezultati skriti"""
    model_config = ConfigDict(from_attributes=True)
    id : int
    text : str
    votes : Optional[int] = None
    percent : Optional[float] = None

class PollOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id : int
    question : str
    description : Optional[str]
    category : str
    owner_id : int
    owner_name : str
    multiple_choice : bool
    is_anonymous : bool
    hide_results : bool
    is_closed : bool
    closes_at : Optional[datetime]
    created_at : datetime
    total_votes : int
    my_votes : list[int]          # id variantov, za kotorie golosoval ia
    options : list[OptionOut]


#----------------------------- VOTES -----------------------------#

class VoteCreate(BaseModel):
    """POST /polls/{id}/vote"""
    option_ids : list[int] = Field(min_length=1)

class VoterOut(BaseModel):
    """GET /polls/{id}/voters"""
    model_config = ConfigDict(from_attributes=True)
    user_name : str
    option_text : str
    created_at : datetime

class ResultItem(BaseModel):
    """odna stroka v /results (format, kotoriy zhdet frontend/js/poll.js)"""
    option_id : int
    option_text : str
    votes : int
    percent : float

class ResultsOut(BaseModel):
    """GET /polls/{id}/results"""
    poll_id : int
    total_votes : int
    results : list[ResultItem]
