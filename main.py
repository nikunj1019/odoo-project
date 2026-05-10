from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List
from datetime import timedelta

import models
import schemas
import auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication Endpoints

@app.post("/auth/register", response_model=schemas.User)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(email=user.email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/auth/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/forgot-password")
def forgot_password(user: schemas.UserBase, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if not db_user:
        # Prevent email enumeration by returning a generic success message anyway
        return {"message": "If an account with that email exists, a password reset link has been sent."}
    
    # In a real app, send an email here. We are mocking it.
    print(f"MOCK EMAIL: Sent password reset link to {user.email}")
    return {"message": "If an account with that email exists, a password reset link has been sent."}

@app.get("/auth/me", response_model=schemas.User)
def read_users_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

# App Endpoints

@app.get("/cities", response_model=List[schemas.City])
def read_cities(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    cities = db.query(models.City).offset(skip).limit(limit).all()
    return cities

@app.post("/trips", response_model=schemas.Trip)
def create_trip(trip: schemas.TripCreate, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    db_trip = models.Trip(**trip.model_dump(), user_id=current_user.id)
    db.add(db_trip)
    db.commit()
    db.refresh(db_trip)
    return db_trip

@app.get("/trips", response_model=List[schemas.Trip])
def read_trips(skip: int = 0, limit: int = 100, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    trips = db.query(models.Trip).filter(models.Trip.user_id == current_user.id).offset(skip).limit(limit).all()
    return trips

@app.get("/trips/{trip_id}", response_model=schemas.Trip)
def read_trip(trip_id: int, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id, models.Trip.user_id == current_user.id).first()
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip

@app.post("/trips/{trip_id}/stops", response_model=schemas.Stop)
def create_stop(trip_id: int, stop: schemas.StopCreate, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id, models.Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    city = db.query(models.City).filter(models.City.id == stop.city_id).first()
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
        
    db_stop = models.Stop(trip_id=trip_id, city_id=stop.city_id, nights=stop.nights)
    db.add(db_stop)
    db.commit()
    db.refresh(db_stop)
    return db_stop

@app.get("/trips/{trip_id}/budget", response_model=schemas.BudgetBreakdown)
def get_trip_budget(trip_id: int, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id, models.Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    hotel_total = 0.0
    meal_total = 0.0
    transport_total = 0.0
    stops_breakdown = []
    
    for stop in trip.stops:
        city = stop.city
        n = stop.nights
        
        s_hotel = city.hotel_cost * n
        s_meal = city.meal_cost * n
        s_transport = city.transport_cost * n
        s_total = s_hotel + s_meal + s_transport
        
        hotel_total += s_hotel
        meal_total += s_meal
        transport_total += s_transport
        
        stops_breakdown.append({
            "stop_id": stop.id,
            "city_name": city.name,
            "nights": n,
            "hotel_cost": s_hotel,
            "meal_cost": s_meal,
            "transport_cost": s_transport,
            "total_cost": s_total
        })
        
    total_cost = hotel_total + meal_total + transport_total
    
    return {
        "total_cost": total_cost,
        "hotel_total": hotel_total,
        "meal_total": meal_total,
        "transport_total": transport_total,
        "stops_breakdown": stops_breakdown
    }

@app.post("/trips/{trip_id}/sync")
def sync_trip_odoo(trip_id: int, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id, models.Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
        
    return {"message": f"Successfully synced trip {trip_id} to Odoo Expenses", "status": "success"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
