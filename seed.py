from database import SessionLocal, engine, Base
from models import City, Trip, Stop, User
import auth

# Create tables
Base.metadata.create_all(bind=engine)

def seed_data():
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(City).first():
            print("Database already seeded.")
            return

        # Seed initial user
        hashed_pw = auth.get_password_hash("password123")
        user1 = User(email="test@example.com", hashed_password=hashed_pw)
        db.add(user1)
        db.commit()
        db.refresh(user1)

        cities_data = [
            {"name": "Paris", "hotel_cost": 150.0, "meal_cost": 60.0, "transport_cost": 20.0},
            {"name": "London", "hotel_cost": 180.0, "meal_cost": 70.0, "transport_cost": 25.0},
            {"name": "Rome", "hotel_cost": 120.0, "meal_cost": 50.0, "transport_cost": 15.0},
            {"name": "Tokyo", "hotel_cost": 140.0, "meal_cost": 80.0, "transport_cost": 30.0},
            {"name": "New York", "hotel_cost": 200.0, "meal_cost": 90.0, "transport_cost": 40.0},
            {"name": "Barcelona", "hotel_cost": 110.0, "meal_cost": 45.0, "transport_cost": 15.0},
            {"name": "Sydney", "hotel_cost": 160.0, "meal_cost": 75.0, "transport_cost": 25.0},
            {"name": "Dubai", "hotel_cost": 170.0, "meal_cost": 85.0, "transport_cost": 35.0},
            {"name": "Singapore", "hotel_cost": 150.0, "meal_cost": 65.0, "transport_cost": 20.0},
            {"name": "Amsterdam", "hotel_cost": 160.0, "meal_cost": 60.0, "transport_cost": 20.0},
        ]

        for data in cities_data:
            city = City(**data)
            db.add(city)
        
        db.commit()

        # Seed 3 demo trips for the initial user
        trip1 = Trip(name="Euro Tour", total_budget=3000.0, user_id=user1.id)
        trip2 = Trip(name="Asian Adventure", total_budget=2000.0, user_id=user1.id)
        trip3 = Trip(name="Big Apple", total_budget=1500.0, user_id=user1.id)
        
        db.add_all([trip1, trip2, trip3])
        db.commit()

        # Add stops to Euro Tour
        db.add(Stop(trip_id=trip1.id, city_id=1, nights=3)) # Paris
        db.add(Stop(trip_id=trip1.id, city_id=2, nights=2)) # London
        
        # Add stops to Asian Adventure
        db.add(Stop(trip_id=trip2.id, city_id=4, nights=5)) # Tokyo
        
        db.commit()
        print("Successfully seeded the database with user test@example.com (password123).")

    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
