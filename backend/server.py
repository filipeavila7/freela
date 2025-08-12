from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="E-Commerce API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Product Models
class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    price: float
    category: str
    image_url: str
    featured: bool = False
    stock: int = 0
    rating: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    category: str
    image_url: str
    featured: bool = False
    stock: int = 0
    rating: float = 0.0

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    image_url: Optional[str] = None
    featured: Optional[bool] = None
    stock: Optional[int] = None
    rating: Optional[float] = None

# Cart Models
class CartItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    quantity: int
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CartItemCreate(BaseModel):
    product_id: str
    quantity: int

# Order Models
class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_name: str
    customer_email: str
    customer_phone: str
    customer_address: str
    items: List[dict]
    total_amount: float
    status: str = "pending"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class OrderCreate(BaseModel):
    customer_name: str
    customer_email: str
    customer_phone: str
    customer_address: str
    items: List[dict]
    total_amount: float

# Admin Models
class Admin(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    password: str  # In production, this should be hashed

class AdminLogin(BaseModel):
    username: str
    password: str

# Product Routes
@api_router.get("/products", response_model=List[Product])
async def get_products(
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    search: Optional[str] = None,
    featured: Optional[bool] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=50)
):
    """Get products with optional filtering and pagination"""
    query = {}
    
    if category:
        query["category"] = {"$regex": category, "$options": "i"}
    if min_price is not None:
        query["price"] = {"$gte": min_price}
    if max_price is not None:
        if "price" not in query:
            query["price"] = {}
        query["price"]["$lte"] = max_price
    if search:
        query["name"] = {"$regex": search, "$options": "i"}
    if featured is not None:
        query["featured"] = featured
    
    skip = (page - 1) * limit
    products = await db.products.find(query).skip(skip).limit(limit).to_list(limit)
    return [Product(**product) for product in products]

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    """Get a single product by ID"""
    product = await db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**product)

@api_router.post("/products", response_model=Product)
async def create_product(product: ProductCreate):
    """Create a new product"""
    product_dict = product.dict()
    product_obj = Product(**product_dict)
    await db.products.insert_one(product_obj.dict())
    return product_obj

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: str, product: ProductUpdate):
    """Update a product"""
    existing_product = await db.products.find_one({"id": product_id})
    if not existing_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = {k: v for k, v in product.dict().items() if v is not None}
    if update_data:
        await db.products.update_one({"id": product_id}, {"$set": update_data})
    
    updated_product = await db.products.find_one({"id": product_id})
    return Product(**updated_product)

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str):
    """Delete a product"""
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}

# Cart Routes
@api_router.get("/cart", response_model=List[CartItem])
async def get_cart():
    """Get all cart items"""
    cart_items = await db.cart.find().to_list(1000)
    return [CartItem(**item) for item in cart_items]

@api_router.post("/cart", response_model=CartItem)
async def add_to_cart(item: CartItemCreate):
    """Add item to cart"""
    # Check if product exists
    product = await db.products.find_one({"id": item.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check if item already in cart
    existing_item = await db.cart.find_one({"product_id": item.product_id})
    if existing_item:
        # Update quantity
        new_quantity = existing_item["quantity"] + item.quantity
        await db.cart.update_one(
            {"product_id": item.product_id},
            {"$set": {"quantity": new_quantity}}
        )
        updated_item = await db.cart.find_one({"product_id": item.product_id})
        return CartItem(**updated_item)
    else:
        # Add new item
        cart_item = CartItem(**item.dict())
        await db.cart.insert_one(cart_item.dict())
        return cart_item

@api_router.put("/cart/{item_id}")
async def update_cart_item(item_id: str, quantity: int):
    """Update cart item quantity"""
    if quantity <= 0:
        await db.cart.delete_one({"id": item_id})
        return {"message": "Item removed from cart"}
    
    result = await db.cart.update_one(
        {"id": item_id},
        {"$set": {"quantity": quantity}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    return {"message": "Cart item updated"}

@api_router.delete("/cart/{item_id}")
async def remove_from_cart(item_id: str):
    """Remove item from cart"""
    result = await db.cart.delete_one({"id": item_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    return {"message": "Item removed from cart"}

@api_router.delete("/cart")
async def clear_cart():
    """Clear all cart items"""
    await db.cart.delete_many({})
    return {"message": "Cart cleared"}

# Order Routes
@api_router.post("/orders", response_model=Order)
async def create_order(order: OrderCreate):
    """Create a new order"""
    order_obj = Order(**order.dict())
    await db.orders.insert_one(order_obj.dict())
    # Clear cart after order
    await db.cart.delete_many({})
    return order_obj

@api_router.get("/orders", response_model=List[Order])
async def get_orders():
    """Get all orders"""
    orders = await db.orders.find().to_list(1000)
    return [Order(**order) for order in orders]

# Admin Routes
@api_router.post("/admin/login")
async def admin_login(admin: AdminLogin):
    """Admin login"""
    # Simple auth - in production use proper authentication
    if admin.username == "admin" and admin.password == "admin123":
        return {"success": True, "message": "Login successful"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

# Categories Route
@api_router.get("/categories")
async def get_categories():
    """Get all product categories"""
    categories = await db.products.distinct("category")
    return {"categories": categories}

# Initialize with sample products
@api_router.post("/initialize")
async def initialize_data():
    """Initialize database with sample data"""
    # Check if products already exist
    existing_products = await db.products.count_documents({})
    
    if existing_products > 0:
        return {"message": "Data already initialized"}
    
    sample_products = [
        {
            "name": "Escova Elétrica Moderna",
            "description": "Escova de dentes elétrica com tecnologia avançada e design colorido.",
            "price": 89.99,
            "category": "Eletrônicos",
            "image_url": "https://images.unsplash.com/photo-1727755868079-d7a2b287cb48",
            "featured": True,
            "stock": 25,
            "rating": 4.5
        },
        {
            "name": "Kit Produtos de Beleza",
            "description": "Kit completo de cosméticos e produtos para cuidados com a pele.",
            "price": 159.90,
            "category": "Beleza",
            "image_url": "https://images.unsplash.com/photo-1564020426549-fabfb8c467ad",
            "featured": True,
            "stock": 15,
            "rating": 4.8
        },
        {
            "name": "Coleção Fashion Online",
            "description": "Roupas modernas e elegantes para todas as ocasiões.",
            "price": 299.99,
            "category": "Moda",
            "image_url": "https://images.unsplash.com/photo-1539278383962-a7774385fa02",
            "featured": True,
            "stock": 30,
            "rating": 4.3
        },
        {
            "name": "Smartphone Premium",
            "description": "Smartphone de última geração com câmera profissional.",
            "price": 1299.00,
            "category": "Eletrônicos",
            "image_url": "https://images.pexels.com/photos/230544/pexels-photo-230544.jpeg",
            "featured": False,
            "stock": 12,
            "rating": 4.7
        },
        {
            "name": "Decoração Casa Moderna",
            "description": "Itens de decoração para deixar sua casa mais moderna e aconchegante.",
            "price": 199.50,
            "category": "Casa",
            "image_url": "https://images.pexels.com/photos/4202325/pexels-photo-4202325.jpeg",
            "featured": False,
            "stock": 20,
            "rating": 4.2
        },
        {
            "name": "Workspace Profissional",
            "description": "Kit completo para montar seu escritório em casa.",
            "price": 799.99,
            "category": "Escritório",
            "image_url": "https://images.unsplash.com/photo-1688561808434-886a6dd97b8c",
            "featured": False,
            "stock": 8,
            "rating": 4.6
        }
    ]
    
    for product_data in sample_products:
        product = Product(**product_data)
        await db.products.insert_one(product.dict())
    
    return {"message": f"Initialized {len(sample_products)} products"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()