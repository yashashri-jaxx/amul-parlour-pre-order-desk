import csv
import sys
from pathlib import Path
from datetime import date

from app.database import Base, engine, SessionLocal
from app.models import (
    Parlour,
    User,
    Product,
    Order,
    OrderItem,
    Complaint
)
from app.security import hash_password


# Shared password for all demo accounts
DEMO_PASSWORD = "Amul@2606"


# Read CSV files
def read_csv(file_path):
    with open(file_path, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


# Load seed data into the database
def load(seed_dir):

    seed_path = Path(seed_dir)

    if not seed_path.is_dir():
        raise FileNotFoundError(
            f"Seed directory not found: {seed_path}"
        )

    # Remove existing tables and recreate them
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # Hash the demo password only once
    password_hash = hash_password(DEMO_PASSWORD)

    db = SessionLocal()

    try:

        # =================================
        # 1. LOAD PARLOURS
        # =================================

        rows = read_csv(seed_path / "parlours.csv")

        parlours = [
            Parlour(
                id=int(row["id"]),
                name=row["name"],
                city=row["city"]
            )
            for row in rows
        ]

        db.add_all(parlours)
        db.flush()


        # =================================
        # 2. LOAD USERS
        # =================================

        rows = read_csv(seed_path / "users.csv")

        users = [
            User(
                id=int(row["id"]),
                full_name=row["full_name"],
                email=row["email"],
                role=row["role"],
                parlour_id=(
                    int(row["parlour_id"])
                    if row["parlour_id"]
                    else None
                ),
                hashed_password=password_hash
            )
            for row in rows
        ]

        db.add_all(users)
        db.flush()


        # =================================
        # 3. LOAD PRODUCTS
        # =================================

        rows = read_csv(seed_path / "products.csv")

        products = [
            Product(
                id=int(row["id"]),
                parlour_id=int(row["parlour_id"]),
                name=row["name"],
                category=row["category"],
                price_inr=int(row["price_inr"]),
                stock=int(row["stock"])
            )
            for row in rows
        ]

        db.add_all(products)
        db.flush()


        # =================================
        # 4. LOAD ORDERS
        # =================================

        rows = read_csv(seed_path / "orders.csv")

        orders = [
            Order(
                id=int(row["id"]),
                customer_id=int(row["customer_id"]),
                parlour_id=int(row["parlour_id"]),
                pickup_slot=row["pickup_slot"],
                status=row["status"],
                placed_on=date.fromisoformat(row["placed_on"]),
                total_inr=int(row["total_inr"])
            )
            for row in rows
        ]

        db.add_all(orders)
        db.flush()


        # =================================
        # 5. LOAD ORDER ITEMS
        # =================================

        rows = read_csv(seed_path / "order_items.csv")

        order_items = [
            OrderItem(
                order_id=int(row["order_id"]),
                product_id=int(row["product_id"]),
                quantity=int(row["quantity"]),
                unit_price_inr=int(row["unit_price_inr"])
            )
            for row in rows
        ]

        db.add_all(order_items)
        db.flush()


        # =================================
        # 6. LOAD COMPLAINTS
        # =================================

        rows = read_csv(seed_path / "complaints.csv")

        complaints = [
            Complaint(
                id=int(row["id"]),
                customer_id=int(row["customer_id"]),
                parlour_id=int(row["parlour_id"]),
                text=row["text"],
                true_category=row["true_category"],
                true_priority=row["true_priority"],
                created_on=date.fromisoformat(row["created_on"]),

                # Initial placeholder values
                category="other",
                priority="P3",
                sentiment="neutral",
                summary="",
                needs_review=False,
                embedding="[]"
            )
            for row in rows
        ]

        db.add_all(complaints)

        # Save everything
        db.commit()


        # =================================
        # PRINT TABLE COUNTS
        # =================================

        tables = [
            ("parlours", Parlour),
            ("users", User),
            ("products", Product),
            ("orders", Order),
            ("order_items", OrderItem),
            ("complaints", Complaint)
        ]

        for table_name, model in tables:
            count = db.query(model).count()
            print(f"{table_name}: {count}")


    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# Run as a Python module
if __name__ == "__main__":

    directory = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "seed_data"
    )

    load(directory)