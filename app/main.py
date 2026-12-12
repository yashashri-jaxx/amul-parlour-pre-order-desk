import time
import logging
from datetime import date
import json
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Query,
    BackgroundTasks,
    UploadFile,
    File,
    Response
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.config import (
    JWT_SECRET,
    TOKEN_MINUTES,
    NOTIFY_LOG,
    UPLOAD_DIR
)
from app.database import get_db
from app.models import (
    User,
    Parlour,
    Product,
    Order,
    OrderItem,
    Complaint
)
from app.schemas import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    OrderCreate,
    OrderStatusUpdate,
    ComplaintCreate,
    ComplaintResponse,
    ProductCreate,
    ProductUpdate,
    ProductResponse,
)
from app.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.deps import get_current_user, require_roles
from app.mock_ai import generate_embedding, calculate_similarity
from app.triage import triage_complaint
import mock_desk_ai

app = FastAPI(
    title="Amul Parlour Pre-Order Desk",
    description="Role-Based Order, Stock and Complaint Management",
    version="1.0.0"
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# ==========================================
# REQUEST PROCESSING MIDDLEWARE
# ==========================================

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("amul.request")


@app.middleware("http")
async def process_time_middleware(request, call_next):

    # Record start time
    start_time = time.perf_counter()

    # Process the request
    response = await call_next(request)

    # Calculate processing time
    process_time = time.perf_counter() - start_time

    # Add response header with six decimal places
    response.headers["x-process-time"] = f"{process_time:.6f}"

    # Log request information
    logger.info(
        "%s %s %s %.3f ms",
        request.method,
        request.url.path,
        response.status_code,
        process_time * 1000
    )

    return response


# ==========================================
# HOME ROUTE
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Amul Parlour Pre-Order Desk API is running"
    }


# ==========================================
# CUSTOMER REGISTRATION
# ==========================================

@app.post("/auth/register", response_model=UserResponse, status_code=201)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):

    email = data.email.strip().lower()

    # Check whether email already exists
    existing_user = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    # Create new customer
    new_user = User(
        full_name=data.full_name,
        email=email,
        role="customer",
        parlour_id=None,
        hashed_password=hash_password(data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# ==========================================
# CUSTOMER LOGIN
# ==========================================

@app.post("/auth/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    email = data.email.strip().lower()

    user = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    # Check password length and credentials
    if (
        len(data.password.encode("utf-8")) > 72
        or user is None
        or not verify_password(data.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Generate JWT token
    access_token = create_access_token(
        user_id=user.id,
        role=user.role
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": TOKEN_MINUTES * 60
    }
# ==========================================
# SWAGGER LOGIN
# ==========================================

@app.post("/auth/token")
def swagger_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    email = form_data.username.strip().lower()

    user = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    if (
        user is None
        or len(form_data.password.encode("utf-8")) > 72
        or not verify_password(
            form_data.password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        user_id=user.id,
        role=user.role
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

# ==========================================
# GET CURRENT USER
# ==========================================

@app.get("/users/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user)
):

    return current_user

# ==========================================
# CREATE CUSTOMER ORDER
# ==========================================

@app.post("/orders", status_code=201)
def create_order(
    data: OrderCreate,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):

    # STEP 1: Check whether parlour exists

    parlour = db.query(Parlour).filter(
        Parlour.id == data.parlour_id
    ).first()

    if parlour is None:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    # STEP 2: Validate every product before changing stock

    selected_products = []

    total = 0

    for item in data.items:

        product = db.query(Product).filter(
            Product.id == item.product_id
        ).first()

        # Check whether product exists
        if product is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        # Check whether product belongs to this parlour
        if product.parlour_id != data.parlour_id:
            raise HTTPException(
                status_code=400,
                detail="Product belongs to another parlour"
            )

        # Check available stock
        if item.quantity > product.stock:
            raise HTTPException(
                status_code=409,
                detail="Insufficient stock"
            )

        selected_products.append((product, item.quantity))

        total += product.price_inr * item.quantity

    # STEP 3: Create the order

    new_order = Order(
        customer_id=current_user.id,
        parlour_id=data.parlour_id,
        pickup_slot=data.pickup_slot,
        status="placed",
        placed_on=date.today(),
        total_inr=total
    )

    try:

        db.add(new_order)
        db.flush()

        # STEP 4: Reduce stock and create order items

        response_items = []

        for product, quantity in selected_products:

            old_price = product.price_inr

            product.stock -= quantity

            order_item = OrderItem(
                order_id=new_order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price_inr=old_price
            )

            db.add(order_item)

            response_items.append({
                "product_id": product.id,
                "name": product.name,
                "quantity": quantity,
                "unit_price_inr": old_price
            })

        # STEP 5: Save all changes

        db.commit()
        db.refresh(new_order)

        # STEP 6: Return the order details

        response_items.sort(
            key=lambda item: item["product_id"]
        )

        return {
            "id": new_order.id,
            "customer_id": new_order.customer_id,
            "parlour_id": new_order.parlour_id,
            "pickup_slot": new_order.pickup_slot,
            "status": new_order.status,
            "placed_on": new_order.placed_on.isoformat(),
            "total_inr": new_order.total_inr,
            "items": response_items
        }

    except Exception:
        db.rollback()
        raise

  # ==========================================
# ORDER RESPONSE HELPER
# ==========================================

def order_to_dict(order):

    items = []

    for item in order.items:

        items.append({
            "product_id": item.product_id,
            "name": item.product.name,
            "quantity": item.quantity,
            "unit_price_inr": item.unit_price_inr
        })

    items.sort(key=lambda item: item["product_id"])

    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "parlour_id": order.parlour_id,
        "pickup_slot": order.pickup_slot,
        "status": order.status,
        "placed_on": order.placed_on.isoformat(),
        "total_inr": order.total_inr,
        "items": items
    }

# ==========================================
# BACKGROUND NOTIFICATION
# ==========================================

def write_ready_notification(order_id: int, customer_email: str):

    log_path = Path(NOTIFY_LOG)

    # Create parent folder if necessary
    log_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Append notification to the file
    with log_path.open("a", encoding="utf-8") as file:

        file.write(
            f"ORDER {order_id} READY notify {customer_email}\n"
        )
  # ==========================================
# GET ALL VISIBLE ORDERS
# ==========================================

@app.get("/orders")
def get_orders(
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    query = db.query(Order)

    # Customers see only their own orders
    if current_user.role == "customer":

        query = query.filter(
            Order.customer_id == current_user.id
        )

    # Managers see only their parlour orders
    elif current_user.role == "parlour_manager":

        query = query.filter(
            Order.parlour_id == current_user.parlour_id
        )

    # Admins see all orders
    elif current_user.role != "admin":

        query = query.filter(Order.id == -1)

    # Optional status filter
    if status is not None:

        query = query.filter(
            Order.status == status
        )

    # Newest orders first
    orders = (
        query
        .order_by(Order.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        order_to_dict(order)
        for order in orders
    ]

# ==========================================
# GET ONE ORDER
# ==========================================

@app.get("/orders/{order_id}")
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    # Check whether order exists
    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Customer can see only their own order
    if (
        current_user.role == "customer"
        and order.customer_id != current_user.id
    ):
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Manager can see only their parlour orders
    if (
        current_user.role == "parlour_manager"
        and order.parlour_id != current_user.parlour_id
    ):
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order_to_dict(order)

# ==========================================
# UPDATE ORDER STATUS
# ==========================================

@app.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # STEP 1: Find the order

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # STEP 2: Customer can access only their own order

    if (
        current_user.role == "customer"
        and order.customer_id != current_user.id
    ):
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # STEP 3: Customers can only cancel orders

    if (
        current_user.role == "customer"
        and data.status != "cancelled"
    ):
        raise HTTPException(
            status_code=403,
            detail="Access Denied"
        )

    # STEP 4: Manager can access only their parlour

    if (
        current_user.role == "parlour_manager"
        and order.parlour_id != current_user.parlour_id
    ):
        raise HTTPException(
            status_code=403,
            detail="Access Denied"
        )

    # STEP 5: Customer can cancel only placed orders

    if (
        current_user.role == "customer"
        and data.status == "cancelled"
        and order.status != "placed"
    ):
        raise HTTPException(
            status_code=409,
            detail="Order cannot be cancelled"
        )

    # STEP 6: Allowed status transitions

    allowed_transitions = {
        "placed": ["accepted", "cancelled"],
        "accepted": ["preparing", "cancelled"],
        "preparing": ["ready"],
        "ready": ["collected"],
        "collected": [],
        "cancelled": []
    }

    if data.status not in allowed_transitions.get(order.status, []):
        raise HTTPException(
            status_code=409,
            detail="Invalid order status transition"
        )

    # STEP 7: Restore stock when order is cancelled

    try:

        if data.status == "cancelled":

            for item in order.items:
                item.product.stock += item.quantity

        order.status = data.status

        db.commit()
        db.refresh(order)

        # Send notification when order becomes ready
        if data.status == "ready":

            background_tasks.add_task(
        write_ready_notification,
        order.id,
        order.customer.email
    )

        return order_to_dict(order)

    except Exception:
        db.rollback()
        raise

 # ==========================================
# PARLOUR REVENUE ANALYTICS
# ==========================================

@app.get("/admin/analytics/parlours")
def parlour_analytics(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):

    # Get all parlours and their collected orders
    results = (
        db.query(
            Parlour.id.label("parlour_id"),
            Parlour.name.label("name"),

            func.count(Order.id).label("completed_orders"),

            func.coalesce(
                func.sum(Order.total_inr), 0
            ).label("completed_revenue_inr"),

            func.avg(
                Order.total_inr
            ).label("average_order_value")
        )

        # LEFT JOIN keeps parlours without collected orders
        .outerjoin(
            Order,
            (Order.parlour_id == Parlour.id)
            & (Order.status == "collected")
        )

        .group_by(
            Parlour.id,
            Parlour.name
        )

        .order_by(
            func.coalesce(
                func.sum(Order.total_inr), 0
            ).desc(),
            Parlour.id.asc()
        )

        .all()
    )

    # Prepare the response
    response = []

    for row in results:

        response.append({
            "parlour_id": row.parlour_id,
            "name": row.name,
            "completed_orders": row.completed_orders,
            "completed_revenue_inr": row.completed_revenue_inr,

            "avg_order_value_inr": (
                round(row.average_order_value, 1)
                if row.average_order_value is not None
                else None
            )
        })

    return response   

# ==========================================
# DOCUMENT ACCESS PERMISSION
# ==========================================

def check_document_access(
    parlour_id: int,
    current_user: User,
    db: Session
):

    # STEP 1: Check user role
    if current_user.role not in ["parlour_manager", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Access Denied"
        )

    # STEP 2: Check parlour exists
    parlour = db.query(Parlour).filter(
        Parlour.id == parlour_id
    ).first()

    if parlour is None:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    # STEP 3: Manager can access only own parlour
    if (
        current_user.role == "parlour_manager"
        and current_user.parlour_id != parlour_id
    ):
        raise HTTPException(
            status_code=403,
            detail="Access Denied"
        )

    return parlour

# ==========================================
# UPLOAD PARLOUR DOCUMENT
# ==========================================

@app.post("/parlours/{parlour_id}/documents", status_code=201)
async def upload_document(
    parlour_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check permissions
    check_document_access(
        parlour_id,
        current_user,
        db
    )

    # Keep only the final filename
    raw_name = file.filename or "upload.bin"

    safe_name = Path(
        raw_name.replace("\\", "/")
    ).name

    if not safe_name or safe_name in [".", ".."]:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    # Create parlour-specific folder
    folder = Path(UPLOAD_DIR) / f"parlour_{parlour_id}"

    folder.mkdir(
        parents=True,
        exist_ok=True
    )

    # Read uploaded file
    content = await file.read()

    # Save document
    file_path = folder / safe_name
    file_path.write_bytes(content)

    return {
        "filename": safe_name,
        "size": len(content)
    }

# ==========================================
# DOWNLOAD PARLOUR DOCUMENT
# ==========================================

@app.get("/parlours/{parlour_id}/documents/{name}")
def download_document(
    parlour_id: int,
    name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check permissions
    check_document_access(
        parlour_id,
        current_user,
        db
    )

    # Keep only the final filename
    safe_name = Path(
        name.replace("\\", "/")
    ).name

    if not safe_name or safe_name in [".", ".."]:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Locate document
    file_path = (
        Path(UPLOAD_DIR)
        / f"parlour_{parlour_id}"
        / safe_name
    )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Return document bytes
    return Response(
        content=file_path.read_bytes(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"'
        }
    )


# ==========================================
# CREATE CUSTOMER COMPLAINT
# ==========================================

@app.post("/complaints", response_model=ComplaintResponse, status_code=201)
def create_complaint(
    data: ComplaintCreate,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):

    # STEP 1: Check whether parlour exists
    parlour = db.query(Parlour).filter(
        Parlour.id == data.parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    # STEP 2: Analyze complaint using triage system
    analysis = triage_complaint(data.text)

    # STEP 2.1: Generate embedding
    embedding = mock_desk_ai.mock_embed(data.text)

    # STEP 3: Create complaint record
    complaint = Complaint(
        customer_id=current_user.id,
        parlour_id=data.parlour_id,
        text=data.text,
        created_on=date.today(),
        category=analysis["category"],
        priority=analysis["priority"],
        sentiment=analysis["sentiment"],
        summary=analysis["summary"],
        needs_review=analysis["needs_review"],
        embedding=json.dumps(embedding)
    )

    # STEP 4: Save complaint
    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    return complaint



# ==========================================
# GET COMPLAINTS
# ==========================================

@app.get("/complaints", response_model=list[ComplaintResponse])
def get_complaints(
    current_user: User = Depends(require_roles("parlour_manager", "admin")),
    db: Session = Depends(get_db)
):
    query = db.query(Complaint)

    if current_user.role == "parlour_manager":
        query = query.filter(
            Complaint.parlour_id == current_user.parlour_id
        )

    return query.order_by(Complaint.id.desc()).all()


# ==========================================
# COSINE SIMILARITY
# ==========================================

def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = sum(x * x for x in a) ** 0.5
    magnitude_b = sum(y * y for y in b) ** 0.5

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


# ==========================================
# SEARCH SIMILAR COMPLAINTS
# ==========================================

@app.get("/complaints/similar")
def search_similar_complaints(
    q: str = Query(..., min_length=3),
    k: int = Query(3, ge=1, le=10),
    current_user: User = Depends(require_roles("parlour_manager", "admin")),
    db: Session = Depends(get_db)
):
    # Generate embedding for the search query
    new_embedding = mock_desk_ai.mock_embed(q)

    # Get complaints visible to this user
    query = db.query(Complaint)

    if current_user.role == "parlour_manager":
        query = query.filter(
            Complaint.parlour_id == current_user.parlour_id
        )

    complaints = query.all()

    results = []

    for complaint in complaints:
        old_embedding = json.loads(complaint.embedding)

        similarity = cosine_similarity(
            new_embedding,
            old_embedding
        )

        results.append({
            "complaint_id": complaint.id,
            "text": complaint.text,
            "category": complaint.category,
            "similarity": similarity
        })

    # Highest similarity first; lower ID wins ties
    results.sort(
        key=lambda item: (-item["similarity"], item["complaint_id"])
    )

    # Round scores for the response
    for item in results:
        item["similarity"] = round(item["similarity"], 6)

    return results[:k]

# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],

    allow_credentials=True,

    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE"
    ],

    allow_headers=[
        "Authorization",
        "Content-Type"
    ]
)


# ==========================================
# GET PRODUCTS
# ==========================================

@app.get("/products", response_model=list[ProductResponse])
def get_products(
    parlour_id: int,
    db: Session = Depends(get_db)
):
    products = db.query(Product).filter(
        Product.parlour_id == parlour_id
    ).all()

    return products

@app.post("/products", response_model=ProductResponse, status_code=201)
def create_product(
    data: ProductCreate,
    current_user: User = Depends(require_roles("parlour_manager", "admin")),
    db: Session = Depends(get_db)
):
    # Check whether parlour exists
    parlour = db.query(Parlour).filter(
        Parlour.id == data.parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    # Managers can add products only to their own parlour
    if (
        current_user.role == "parlour_manager"
        and current_user.parlour_id != data.parlour_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can manage only your own parlour"
        )

    product = Product(
        parlour_id=data.parlour_id,
        name=data.name,
        category=data.category,
        price_inr=data.price_inr,
        stock=data.stock
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return product

# ==========================================
# UPDATE PRODUCT
# ==========================================

@app.patch("/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    data: ProductUpdate,
    current_user: User = Depends(require_roles("parlour_manager", "admin")),
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    if (
        current_user.role == "parlour_manager"
        and current_user.parlour_id != product.parlour_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can manage only your own parlour"
        )

    update_data = data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(product, key, value)

    db.commit()
    db.refresh(product)

    return product