from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Boolean,
    Text,
    ForeignKey,
    CheckConstraint
)

from sqlalchemy.orm import relationship

from app.database import Base


# ==========================================
# 1. PARLOURS TABLE
# ==========================================

class Parlour(Base):
    __tablename__ = "parlours"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)

    # Relationships
    products = relationship("Product", back_populates="parlour")
    orders = relationship("Order", back_populates="parlour")
    users = relationship("User", back_populates="parlour")
    complaints = relationship("Complaint", back_populates="parlour")


# ==========================================
# 2. USERS TABLE
# ==========================================

class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('customer', 'parlour_manager', 'admin')",
            name="ck_users_role"
        ),
    )

    id = Column(Integer, primary_key=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    role = Column(String, nullable=False)

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=True
    )

    hashed_password = Column(String, nullable=False)

    # Relationships
    parlour = relationship("Parlour", back_populates="users")

    orders = relationship(
        "Order",
        back_populates="customer",
        foreign_keys="Order.customer_id"
    )

    complaints = relationship("Complaint", back_populates="customer")


# ==========================================
# 3. PRODUCTS TABLE
# ==========================================

class Product(Base):
    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint(
            "price_inr > 0",
            name="ck_products_price_pos"
        ),
        CheckConstraint(
            "stock >= 0",
            name="ck_products_stock_nonneg"
        ),
    )

    id = Column(Integer, primary_key=True)

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    price_inr = Column(Integer, nullable=False)
    stock = Column(Integer, nullable=False)

    # Relationships
    parlour = relationship("Parlour", back_populates="products")

    order_items = relationship("OrderItem", back_populates="product")


# ==========================================
# 4. ORDERS TABLE
# ==========================================

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=False
    )

    pickup_slot = Column(String, nullable=False)
    status = Column(String, nullable=False)
    placed_on = Column(Date, nullable=False)
    total_inr = Column(Integer, nullable=False)

    # Relationships
    customer = relationship(
        "User",
        back_populates="orders",
        foreign_keys=[customer_id]
    )

    parlour = relationship("Parlour", back_populates="orders")

    items = relationship("OrderItem", back_populates="order")


# ==========================================
# 5. ORDER ITEMS TABLE
# ==========================================

class OrderItem(Base):
    __tablename__ = "order_items"

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        primary_key=True
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        primary_key=True
    )

    quantity = Column(Integer, nullable=False)
    unit_price_inr = Column(Integer, nullable=False)

    # Relationships
    order = relationship("Order", back_populates="items")

    product = relationship("Product", back_populates="order_items")


# ==========================================
# 6. COMPLAINTS TABLE
# ==========================================

class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True)

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=False
    )

    text = Column(Text, nullable=False)

    true_category = Column(String, nullable=True)
    true_priority = Column(String, nullable=True)

    created_on = Column(Date, nullable=False)

    category = Column(String, nullable=False, default="other")
    priority = Column(String, nullable=False, default="P3")
    sentiment = Column(String, nullable=False, default="neutral")
    summary = Column(String, nullable=False, default="")
    needs_review = Column(Boolean, nullable=False, default=False)

    embedding = Column(Text, nullable=False, default="[]")

    # Relationships
    customer = relationship("User", back_populates="complaints")

    parlour = relationship("Parlour", back_populates="complaints")