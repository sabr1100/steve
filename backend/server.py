from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import List, Optional, Dict
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from pathlib import Path
import os
import uuid
import bcrypt
import jwt
import smtplib
import secrets
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Initialize Stripe checkout
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')

# Email settings (optional - for email verification)
SMTP_HOST = os.environ.get('SMTP_HOST', '')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
SMTP_USER = os.environ.get('SMTP_USER', '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')

# JWT settings
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    is_verified: bool = False
    verification_token: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    slug: str
    description: str
    benefits: List[str]
    ingredients: List[str]
    price_125ml: Optional[float] = None
    price_250ml: Optional[float] = None
    price: float
    image_url: str
    category: str
    rating: float = 0.0
    reviews_count: int = 0
    full_content: Optional[List[str]] = []
    headline: Optional[str] = ""
    subtitle: Optional[str] = ""

class CartItem(BaseModel):
    product_id: str
    product_name: str
    size: str
    price: float
    quantity: int
    image_url: str

class Order(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    user_email: str
    user_name: str
    items: List[CartItem]
    total_amount: float
    payment_method: str
    payment_id: Optional[str] = None
    session_id: Optional[str] = None
    status: str = "pending"
    tracking_number: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PaymentTransaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    session_id: str
    payment_id: Optional[str] = None
    amount: float
    currency: str
    payment_method: str
    payment_status: str = "pending"
    status: str = "initiated"
    metadata: Optional[Dict] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Review(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    user_id: str
    user_name: str
    rating: int
    comment: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Wishlist(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    product_ids: List[str] = []

# Email helper
async def send_email(to_email: str, subject: str, html_content: str):
    """Send email - requires SMTP configuration"""
    if not SMTP_USER or not SMTP_PASSWORD:
        print(f"Email sending skipped (SMTP not configured): {subject} to {to_email}")
        return False
    
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = SMTP_USER
        msg['To'] = to_email
        msg['Subject'] = subject
        
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        
        print(f"Email sent: {subject} to {to_email}")
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

# Auth helpers
def create_token(user_id: str, email: str) -> str:
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail="Missing token")
    token = authorization.split(' ')[1]
    return verify_token(token)

# Auth routes
@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = bcrypt.hashpw(user_data.password.encode(), bcrypt.gensalt())
    verification_token = secrets.token_urlsafe(32)
    
    user = User(
        email=user_data.email,
        name=user_data.name,
        is_verified=False,
        verification_token=verification_token
    )
    user_dict = user.model_dump()
    user_dict['created_at'] = user_dict['created_at'].isoformat()
    user_dict['password'] = hashed_password.decode()
    
    await db.users.insert_one(user_dict)
    
    # Send verification email (optional if SMTP is configured)
    frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
    verification_link = f"{frontend_url}/verify-email?token={verification_token}"
    await send_email(
        user.email,
        "Verify your Healer Marah account",
        f"""
        <html>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #9333ea;">Welcome to Healer Marah!</h2>
                <p>Hi {user.name},</p>
                <p>Thank you for registering. Please verify your email address by clicking the button below:</p>
                <a href="{verification_link}" 
                   style="display: inline-block; background-color: #9333ea; color: white; padding: 12px 24px; 
                          text-decoration: none; border-radius: 6px; margin: 20px 0;">
                    Verify Email
                </a>
                <p>Or copy this link: <br/>{verification_link}</p>
                <p>Best regards,<br/>Healer Marah Team</p>
            </body>
        </html>
        """
    )
    
    token = create_token(user.id, user.email)
    
    return {
        "token": token,
        "user": {"id": user.id, "email": user.email, "name": user.name, "is_verified": user.is_verified},
        "message": "Registration successful. Please check your email to verify your account."
    }

@api_router.post("/auth/login")
async def login(login_data: UserLogin):
    user = await db.users.find_one({"email": login_data.email}, {"_id": 0})
    if not user or not bcrypt.checkpw(login_data.password.encode(), user['password'].encode()):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user['id'], user['email'])
    return {"token": token, "user": {"id": user['id'], "email": user['email'], "name": user['name']}}

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user['user_id']}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@api_router.post("/auth/verify-email")
async def verify_email(token: str):
    user = await db.users.find_one({"verification_token": token}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid verification token")
    
    if user.get('is_verified'):
        return {"message": "Email already verified"}
    
    await db.users.update_one(
        {"id": user['id']},
        {"$set": {"is_verified": True, "verification_token": None}}
    )
    
    return {"message": "Email verified successfully"}

# Product routes
@api_router.get("/products", response_model=List[Product])
async def get_products(category: Optional[str] = None, search: Optional[str] = None):
    query = {}
    if category:
        query['category'] = category
    if search:
        query['$or'] = [
            {'name': {'$regex': search, '$options': 'i'}},
            {'description': {'$regex': search, '$options': 'i'}}
        ]
    
    products = await db.products.find(query, {"_id": 0}).sort("displayOrder", 1).to_list(100)
    return products

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

# Cart routes
@api_router.post("/cart")
async def add_to_cart(item: CartItem, current_user: dict = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    
    if not cart:
        cart = {"user_id": current_user['user_id'], "items": []}
    
    # Check if item exists
    existing_index = None
    for i, cart_item in enumerate(cart['items']):
        if cart_item['product_id'] == item.product_id and cart_item['size'] == item.size:
            existing_index = i
            break
    
    if existing_index is not None:
        cart['items'][existing_index]['quantity'] += item.quantity
    else:
        cart['items'].append(item.model_dump())
    
    await db.carts.update_one(
        {"user_id": current_user['user_id']},
        {"$set": cart},
        upsert=True
    )
    
    return {"message": "Item added to cart", "cart": cart}

@api_router.get("/cart")
async def get_cart(current_user: dict = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    if not cart:
        return {"user_id": current_user['user_id'], "items": []}
    return cart

@api_router.put("/cart/{product_id}")
async def update_cart_item(product_id: str, size: str, quantity: int, current_user: dict = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    for item in cart['items']:
        if item['product_id'] == product_id and item['size'] == size:
            if quantity <= 0:
                cart['items'].remove(item)
            else:
                item['quantity'] = quantity
            break
    
    await db.carts.update_one({"user_id": current_user['user_id']}, {"$set": cart})
    return {"message": "Cart updated", "cart": cart}

@api_router.delete("/cart/{product_id}")
async def remove_from_cart(product_id: str, size: str, current_user: dict = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    cart['items'] = [item for item in cart['items'] if not (item['product_id'] == product_id and item['size'] == size)]
    
    await db.carts.update_one({"user_id": current_user['user_id']}, {"$set": cart})
    return {"message": "Item removed from cart", "cart": cart}

@api_router.delete("/cart")
async def clear_cart(current_user: dict = Depends(get_current_user)):
    await db.carts.update_one(
        {"user_id": current_user['user_id']},
        {"$set": {"items": []}}
    )
    return {"message": "Cart cleared"}

# Payment routes - Stripe Checkout
@api_router.post("/payments/stripe/checkout")
async def create_stripe_checkout(
    request_data: dict,
    http_request: Request,
    current_user: dict = Depends(get_current_user)
):
    try:
        # Get cart to calculate total
        cart = await db.carts.find_one({"user_id": current_user['user_id']}, {"_id": 0})
        if not cart or not cart.get('items'):
            raise HTTPException(status_code=400, detail="Cart is empty")
        
        # Calculate total amount from cart
        total_amount = sum(item['price'] * item['quantity'] for item in cart['items'])
        
        # Get origin from request
        origin = str(http_request.base_url).rstrip('/')
        
        # Initialize Stripe checkout
        webhook_url = f"{origin}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # Prepare success and cancel URLs
        success_url = request_data.get('success_url', f"{origin}/order-success?session_id={{CHECKOUT_SESSION_ID}}")
        cancel_url = request_data.get('cancel_url', f"{origin}/checkout")
        
        # Create checkout session
        checkout_request = CheckoutSessionRequest(
            amount=float(total_amount),
            currency="usd",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": current_user['user_id'],
                "user_email": current_user['email'],
                "order_type": "product_purchase"
            }
        )
        
        session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Create payment transaction record
        transaction = PaymentTransaction(
            user_id=current_user['user_id'],
            user_email=current_user['email'],
            session_id=session.session_id,
            amount=total_amount,
            currency="usd",
            payment_method="stripe",
            payment_status="pending",
            status="initiated",
            metadata={"cart_items": cart['items']}
        )
        
        transaction_dict = transaction.model_dump()
        transaction_dict['created_at'] = transaction_dict['created_at'].isoformat()
        await db.payment_transactions.insert_one(transaction_dict)
        
        return {
            "url": session.url,
            "session_id": session.session_id
        }
    except Exception as e:
        print(f"Stripe checkout error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/payments/stripe/guest-checkout")
async def create_stripe_guest_checkout(
    request_data: dict,
    http_request: Request
):
    """Guest checkout without authentication"""
    try:
        cart_items = request_data.get('cart_items', [])
        guest_email = request_data.get('email', 'guest@healermarah.com')
        
        if not cart_items:
            raise HTTPException(status_code=400, detail="Cart is empty")
        
        # Calculate total amount from cart
        total_amount = sum(item['price'] * item['quantity'] for item in cart_items)
        
        # Get origin from request
        origin = str(http_request.base_url).rstrip('/')
        
        # Initialize Stripe checkout
        webhook_url = f"{origin}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # Prepare success and cancel URLs
        success_url = request_data.get('success_url', f"{origin}/order-success?session_id={{CHECKOUT_SESSION_ID}}")
        cancel_url = request_data.get('cancel_url', f"{origin}/checkout")
        
        # Create checkout session
        checkout_request = CheckoutSessionRequest(
            amount=float(total_amount),
            currency="usd",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": "guest",
                "user_email": guest_email,
                "order_type": "guest_purchase"
            }
        )
        
        session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Create payment transaction record
        transaction = PaymentTransaction(
            user_id=None,
            user_email=guest_email,
            session_id=session.session_id,
            amount=total_amount,
            currency="usd",
            payment_method="stripe",
            payment_status="pending",
            status="initiated",
            metadata={"cart_items": cart_items, "guest": True}
        )
        
        transaction_dict = transaction.model_dump()
        transaction_dict['created_at'] = transaction_dict['created_at'].isoformat()
        await db.payment_transactions.insert_one(transaction_dict)
        
        return {
            "url": session.url,
            "session_id": session.session_id
        }
    except Exception as e:
        print(f"Stripe guest checkout error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/payments/stripe/status/{session_id}")
async def get_stripe_payment_status(session_id: str, http_request: Request):
    try:
        # Initialize Stripe checkout
        origin = str(http_request.base_url).rstrip('/')
        webhook_url = f"{origin}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # Get checkout status
        checkout_status: CheckoutStatusResponse = await stripe_checkout.get_checkout_status(session_id)
        
        # Update transaction in database
        transaction = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
        if transaction:
            update_data = {
                "payment_status": checkout_status.payment_status,
                "status": checkout_status.status
            }
            
            # If payment is successful and not already processed
            if checkout_status.payment_status == "paid" and transaction.get('status') != "completed":
                update_data["status"] = "completed"
                
                # Create order
                user = await db.users.find_one({"id": transaction['user_id']}, {"_id": 0})
                cart_items = transaction.get('metadata', {}).get('cart_items', [])
                
                order = Order(
                    user_id=transaction['user_id'],
                    user_email=transaction['user_email'],
                    user_name=user.get('name', ''),
                    items=cart_items,
                    total_amount=transaction['amount'],
                    payment_method="stripe",
                    session_id=session_id,
                    status="completed",
                    tracking_number=f"HM{uuid.uuid4().hex[:12].upper()}"
                )
                
                order_dict = order.model_dump()
                order_dict['created_at'] = order_dict['created_at'].isoformat()
                await db.orders.insert_one(order_dict)
                
                # Clear cart
                await db.carts.update_one(
                    {"user_id": transaction['user_id']},
                    {"$set": {"items": []}}
                )
                
                # Send order confirmation email
                await send_email(
                    transaction['user_email'],
                    "Order Confirmation - Healer Marah",
                    f"""
                    <html>
                        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                            <h2 style="color: #9333ea;">Order Confirmed!</h2>
                            <p>Hi {user.get('name', 'Customer')},</p>
                            <p>Thank you for your order! Your payment has been processed successfully.</p>
                            <p><strong>Order Details:</strong></p>
                            <ul>
                                <li>Order Number: {order.id}</li>
                                <li>Tracking Number: {order.tracking_number}</li>
                                <li>Total Amount: ${transaction['amount']:.2f}</li>
                            </ul>
                            <p>We'll send you another email when your order ships.</p>
                            <p>Best regards,<br/>Healer Marah Team</p>
                        </body>
                    </html>
                    """
                )
            
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": update_data}
            )
        
        return {
            "status": checkout_status.status,
            "payment_status": checkout_status.payment_status,
            "amount_total": checkout_status.amount_total,
            "currency": checkout_status.currency
        }
    except Exception as e:
        print(f"Stripe status check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    try:
        body = await request.body()
        signature = request.headers.get("Stripe-Signature")
        
        origin = str(request.base_url).rstrip('/')
        webhook_url = f"{origin}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        # Handle webhook event
        if webhook_response.event_type == "checkout.session.completed":
            session_id = webhook_response.session_id
            # Update transaction status
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": webhook_response.payment_status}}
            )
        
        return {"status": "success"}
    except Exception as e:
        print(f"Webhook error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

# Order routes
@api_router.post("/orders")
async def create_order(order_data: dict, current_user: dict = Depends(get_current_user)):
    order = Order(
        user_id=current_user['user_id'],
        items=order_data['items'],
        total_amount=order_data['total_amount'],
        payment_method=order_data['payment_method'],
        payment_id=order_data.get('payment_id'),
        status="completed"
    )
    
    order_dict = order.model_dump()
    order_dict['created_at'] = order_dict['created_at'].isoformat()
    
    await db.orders.insert_one(order_dict)
    
    # Clear cart
    await db.carts.update_one(
        {"user_id": current_user['user_id']},
        {"$set": {"items": []}}
    )
    
    return order_dict

@api_router.get("/orders", response_model=List[Order])
async def get_orders(current_user: dict = Depends(get_current_user)):
    orders = await db.orders.find({"user_id": current_user['user_id']}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for order in orders:
        if isinstance(order.get('created_at'), str):
            order['created_at'] = datetime.fromisoformat(order['created_at'])
    return orders

@api_router.get("/orders/{order_id}")
async def get_order(order_id: str, current_user: dict = Depends(get_current_user)):
    order = await db.orders.find_one({"id": order_id, "user_id": current_user['user_id']}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if isinstance(order.get('created_at'), str):
        order['created_at'] = datetime.fromisoformat(order['created_at'])
    
    return order

# Wishlist routes
@api_router.get("/wishlist")
async def get_wishlist(current_user: dict = Depends(get_current_user)):
    wishlist = await db.wishlists.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    if not wishlist:
        return {"user_id": current_user['user_id'], "product_ids": []}
    return wishlist

@api_router.post("/wishlist/{product_id}")
async def add_to_wishlist(product_id: str, current_user: dict = Depends(get_current_user)):
    wishlist = await db.wishlists.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    
    if not wishlist:
        wishlist = {"user_id": current_user['user_id'], "product_ids": []}
    
    if product_id not in wishlist['product_ids']:
        wishlist['product_ids'].append(product_id)
    
    await db.wishlists.update_one(
        {"user_id": current_user['user_id']},
        {"$set": wishlist},
        upsert=True
    )
    
    return {"message": "Added to wishlist", "wishlist": wishlist}

@api_router.delete("/wishlist/{product_id}")
async def remove_from_wishlist(product_id: str, current_user: dict = Depends(get_current_user)):
    wishlist = await db.wishlists.find_one({"user_id": current_user['user_id']}, {"_id": 0})
    if wishlist and product_id in wishlist['product_ids']:
        wishlist['product_ids'].remove(product_id)
        await db.wishlists.update_one({"user_id": current_user['user_id']}, {"$set": wishlist})
    
    return {"message": "Removed from wishlist"}

# Review routes
@api_router.post("/reviews")
async def create_review(review_data: dict, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user['user_id']}, {"_id": 0})
    
    review = Review(
        product_id=review_data['product_id'],
        user_id=current_user['user_id'],
        user_name=user['name'],
        rating=review_data['rating'],
        comment=review_data['comment']
    )
    
    review_dict = review.model_dump()
    review_dict['created_at'] = review_dict['created_at'].isoformat()
    
    await db.reviews.insert_one(review_dict)
    
    # Update product rating (optimized query)
    reviews = await db.reviews.find({"product_id": review_data['product_id']}, {"_id": 0, "rating": 1}).to_list(1000)
    avg_rating = sum(r['rating'] for r in reviews) / len(reviews)
    
    await db.products.update_one(
        {"id": review_data['product_id']},
        {"$set": {"rating": round(avg_rating, 1), "reviews_count": len(reviews)}}
    )
    
    return review_dict

@api_router.get("/reviews/{product_id}", response_model=List[Review])
async def get_reviews(product_id: str):
    reviews = await db.reviews.find({"product_id": product_id}, {"_id": 0}).to_list(100)
    for review in reviews:
        if isinstance(review.get('created_at'), str):
            review['created_at'] = datetime.fromisoformat(review['created_at'])
    return reviews

# Health check endpoint for Kubernetes
@app.get("/health")
async def health_check():
    """Health check endpoint for deployment readiness and liveness probes"""
    return {"status": "healthy", "service": "healer-marah-api"}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database with products
@app.on_event("startup")
async def startup_event():
    # Check if products exist
    count = await db.products.count_documents({})
    if count == 0:
        products = [
            {
                "id": "sac-sg",
                "name": "SAC-SG",
                "slug": "sac-sg",
                "description": "Revolutionary calcium ion delivery system for optimal cellular health and bone strength. The flagship product featuring our patented SAC formulation technology.",
                "benefits": ["Enhances calcium absorption", "Supports bone density", "Improves cellular function", "Detoxifies harmful substances"],
                "ingredients": ["Calcium (SAC Formula)", "Selenium", "Magnesium", "Oyster Shell Extract"],
                "price_125ml": 89.99,
                "price_250ml": 159.99,
                "image_url": "https://images.unsplash.com/photo-1647943746660-1640133068d5?w=500",
                "category": "wellness",
                "rating": 4.8,
                "reviews_count": 124
            },
            {
                "id": "marah-cel",
                "name": "MARAH-CEL",
                "slug": "marah-cel",
                "description": "Advanced cellular regeneration formula designed to support your body's natural healing processes at the cellular level.",
                "benefits": ["Cellular regeneration", "Anti-aging properties", "Enhanced energy", "Immune support"],
                "ingredients": ["Calcium (SAC Formula)", "Coenzyme Q10", "Magnesium", "Selenium"],
                "price_125ml": 94.99,
                "price_250ml": 169.99,
                "image_url": "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?w=500",
                "category": "wellness",
                "rating": 4.7,
                "reviews_count": 89
            },
            {
                "id": "rectrail",
                "name": "RECTRAIL",
                "slug": "rectrail",
                "description": "Specialized recovery formula for athletes and active individuals. Supports muscle recovery and reduces oxidative stress.",
                "benefits": ["Muscle recovery", "Reduces inflammation", "Fights oxidative stress", "Enhances endurance"],
                "ingredients": ["Calcium (SAC Formula)", "Selenium", "Magnesium", "Vitamin D3"],
                "price_125ml": 84.99,
                "price_250ml": 149.99,
                "image_url": "https://images.unsplash.com/photo-1631451095765-2c91616fc9e6?w=500",
                "category": "recovery",
                "rating": 4.9,
                "reviews_count": 156
            },
            {
                "id": "dentosso",
                "name": "DENTOSSO",
                "slug": "dentosso",
                "description": "Dental and bone health formula. Strengthens teeth and supports optimal bone density for lifelong oral health.",
                "benefits": ["Strengthens teeth", "Supports gum health", "Enhances bone density", "Prevents calcium deficiency"],
                "ingredients": ["Calcium (SAC Formula)", "Vitamin K2", "Magnesium", "Phosphorus"],
                "price_125ml": 79.99,
                "price_250ml": 139.99,
                "image_url": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?w=500",
                "category": "dental",
                "rating": 4.6,
                "reviews_count": 67
            },
            {
                "id": "alzi-cel",
                "name": "ALZI-CEL",
                "slug": "alzi-cel",
                "description": "Cognitive support formula designed to maintain brain health and mental clarity with advanced neuroprotective properties.",
                "benefits": ["Supports cognitive function", "Enhances memory", "Neuroprotection", "Mental clarity"],
                "ingredients": ["Calcium (SAC Formula)", "Selenium", "Omega-3 Fatty Acids", "Vitamin B Complex"],
                "price_125ml": 99.99,
                "price_250ml": 179.99,
                "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=500",
                "category": "cognitive",
                "rating": 4.8,
                "reviews_count": 93
            },
            {
                "id": "teen-cel",
                "name": "TEEN-CEL",
                "slug": "teen-cel",
                "description": "Specially formulated for growing teens. Supports healthy development, bone growth, and overall wellness during crucial growth years.",
                "benefits": ["Supports growth", "Bone development", "Enhanced energy", "Immune support"],
                "ingredients": ["Calcium (SAC Formula)", "Magnesium", "Vitamin D3", "Zinc"],
                "price_125ml": 74.99,
                "price_250ml": 129.99,
                "image_url": "https://images.unsplash.com/photo-1584017911766-d451b3d0e843?w=500",
                "category": "youth",
                "rating": 4.7,
                "reviews_count": 78
            },
            {
                "id": "kids-cel",
                "name": "KIDS-CEL",
                "slug": "kids-cel",
                "description": "Gentle formula designed for children's growing bodies. Safe, effective, and tasty way to ensure optimal calcium intake.",
                "benefits": ["Safe for children", "Supports bone growth", "Boosts immunity", "Great taste"],
                "ingredients": ["Calcium (SAC Formula)", "Vitamin D3", "Magnesium", "Natural Flavors"],
                "price_125ml": 69.99,
                "price_250ml": 119.99,
                "image_url": "https://images.unsplash.com/photo-1574790398664-0cb4d8f2b6fa?w=500",
                "category": "kids",
                "rating": 4.9,
                "reviews_count": 112
            },
            {
                "id": "family-bundle",
                "name": "Family Wellness Bundle",
                "slug": "family-bundle",
                "description": "Complete family health package. Includes SAC-SG, TEEN-CEL, and KIDS-CEL for whole family wellness at a special price.",
                "benefits": ["Complete family coverage", "Cost savings", "Comprehensive wellness", "Convenient package"],
                "ingredients": ["See individual product details"],
                "price_125ml": 199.99,
                "price_250ml": 349.99,
                "image_url": "https://images.unsplash.com/photo-1556911220-bff31c812dba?w=500",
                "category": "bundles",
                "rating": 4.9,
                "reviews_count": 145
            }
        ]
        
        await db.products.insert_many(products)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()