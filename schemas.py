from pydantic import BaseModel, EmailStr
from typing import List, Optional

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int

    class Config:
        from_attributes = True

class CityBase(BaseModel):
    name: str
    hotel_cost: float
    meal_cost: float
    transport_cost: float

class CityCreate(CityBase):
    pass

class City(CityBase):
    id: int

    class Config:
        from_attributes = True

class StopBase(BaseModel):
    city_id: int
    nights: int

class StopCreate(StopBase):
    pass

class Stop(StopBase):
    id: int
    trip_id: int
    city: City

    class Config:
        from_attributes = True

class TripBase(BaseModel):
    name: str
    total_budget: float

class TripCreate(TripBase):
    pass

class Trip(TripBase):
    id: int
    user_id: int
    stops: List[Stop] = []

    class Config:
        from_attributes = True

class BudgetBreakdown(BaseModel):
    total_cost: float
    hotel_total: float
    meal_total: float
    transport_total: float
    stops_breakdown: List[dict]
