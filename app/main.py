"""
Main FastAPI application for the ecommerce API.
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.models import (
    AddToCartRequest, CheckoutRequest, Order, Cart, 
    AdminStats, DiscountCode
)
from app.store import store
from typing import Optional
import os

app = FastAPI(
    title="Ecommerce API",
    description="""
    ## Ecommerce Store API
    
    A comprehensive API for managing an ecommerce store with the following features:
    
    ### Client Features
    * **Cart Management**: Add items to cart and view cart contents
    * **Checkout**: Complete orders with optional discount code validation
    * **Discount Codes**: Apply discount codes when available (every nth order)
    
    ### Admin Features
    * **Statistics**: View store statistics including total sales, items purchased, and discount usage
    * **Order Management**: View all orders
    * **Discount Code Management**: Generate and view discount codes
    
    ### Business Rules
    * Every nth order (default: 2) generates a 10% discount code
    * Discount codes can be used only once
    * Discount applies to the entire order
    * Cart is cleared after successful checkout
    
    ### API Documentation
    * **Swagger UI**: Available at `/docs`
    * **ReDoc**: Available at `/redoc`
    * **OpenAPI Schema**: Available at `/openapi.json`
    """,
    version="1.0.0",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "API Support",
        "email": "support@ecommerce-api.com",
    },
    license_info={
        "name": "MIT",
    },
    tags_metadata=[
        {
            "name": "Cart",
            "description": "Operations for managing shopping carts. Add items, view cart contents.",
        },
        {
            "name": "Checkout",
            "description": "Checkout operations to create orders from cart items.",
        },
        {
            "name": "Discount Codes",
            "description": "Operations for checking and managing discount codes.",
        },
        {
            "name": "Admin",
            "description": "Administrative operations for managing the store, viewing statistics, and generating discount codes.",
        },
    ],
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    """Root endpoint - serves the UI."""
    static_file = os.path.join(static_dir, "index.html")
    if os.path.exists(static_file):
        return FileResponse(static_file)
    return {
        "message": "Ecommerce API",
        "version": "1.0.0",
        "docs": "/docs",
        "ui": "/static/index.html"
    }


@app.post(
    "/api/cart/add",
    response_model=Cart,
    status_code=status.HTTP_200_OK,
    tags=["Cart"],
    summary="Add item to cart",
    description="Add a product item to the user's shopping cart. If the item already exists in the cart, the quantity will be updated.",
    response_description="The updated cart with all items",
)
async def add_to_cart(request: AddToCartRequest):
    """
    Add an item to the user's cart.
    
    - **user_id**: Unique identifier for the user
    - **item**: Item details including id, name, price, and quantity
    
    If the item already exists in the cart, the quantity will be incremented.
    """
    try:
        cart = store.add_item_to_cart(
            user_id=request.user_id,
            item_id=request.item.id,
            name=request.item.name,
            price=request.item.price,
            quantity=request.item.quantity
        )
        return cart
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add item to cart: {str(e)}"
        )


@app.get(
    "/api/cart/{user_id}",
    response_model=Cart,
    tags=["Cart"],
    summary="Get user's cart",
    description="Retrieve the shopping cart for a specific user. Returns 404 if the cart doesn't exist.",
    response_description="The user's shopping cart",
    responses={
        404: {"description": "Cart not found"},
        200: {"description": "Cart retrieved successfully"}
    }
)
async def get_cart(user_id: str):
    """
    Get the user's cart.
    
    - **user_id**: Unique identifier for the user
    
    Returns the cart with all items, or 404 if the cart doesn't exist.
    """
    cart = store.get_cart(user_id)
    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart not found"
        )
    return cart


@app.post(
    "/api/checkout",
    response_model=Order,
    status_code=status.HTTP_201_CREATED,
    tags=["Checkout"],
    summary="Checkout and create order",
    description="""
    Complete the checkout process and create an order from the user's cart.
    
    **Features:**
    - Validates discount code if provided
    - Applies 10% discount if code is valid
    - Clears the cart after successful checkout
    - Automatically generates discount code if nth order condition is met
    """,
    response_description="The created order with order details and total amount",
    responses={
        400: {"description": "Cart is empty or invalid discount code"},
        201: {"description": "Order created successfully"}
    }
)
async def checkout(request: CheckoutRequest):
    """
    Checkout and create an order.
    
    - **user_id**: Unique identifier for the user
    - **discount_code**: Optional discount code to apply (10% discount)
    
    The cart will be cleared after successful checkout.
    """
    # Get user's cart
    cart = store.get_cart(request.user_id)
    if not cart or not cart.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cart is empty"
        )
    
    # Validate discount code if provided
    if request.discount_code:
        is_valid, discount_code = store.validate_discount_code(request.discount_code)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already used discount code"
            )
    
    # Create order
    try:
        order = store.create_order(
            user_id=request.user_id,
            items=cart.items,
            discount_code=request.discount_code
        )
        
        # Clear cart after successful checkout
        store.clear_cart(request.user_id)
        
        # Check if we should generate a new discount code
        store.generate_discount_code()
        
        return order
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create order: {str(e)}"
        )


@app.post(
    "/api/admin/discount/generate",
    response_model=DiscountCode,
    status_code=status.HTTP_201_CREATED,
    tags=["Admin"],
    summary="Generate discount code",
    description="""
    Admin endpoint to manually generate a discount code.
    
    **Conditions:**
    - Only generates if the total order count is a multiple of nth_order (default: 2)
    - Activates a pending mock code or creates a new one
    - Returns error if condition is not met
    
    **Note:** Discount codes are automatically generated after checkout when conditions are met.
    """,
    response_description="The generated discount code",
    responses={
        400: {"description": "Discount code cannot be generated - condition not met"},
        201: {"description": "Discount code generated successfully"}
    }
)
async def generate_discount_code():
    """
    Admin endpoint to generate a discount code.
    
    Generates a discount code if the nth order condition is satisfied.
    Returns error if the condition is not met (e.g., not enough orders placed).
    """
    discount_code = store.generate_discount_code()
    if not discount_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Discount code cannot be generated. Need {store.nth_order} orders. Current orders: {store.order_counter}"
        )
    return discount_code


@app.get(
    "/api/admin/stats",
    response_model=AdminStats,
    tags=["Admin"],
    summary="Get store statistics",
    description="""
    Retrieve comprehensive store statistics for the admin dashboard.
    
    **Statistics include:**
    - Total items purchased across all orders
    - Total purchase amount (revenue)
    - List of all discount codes with their status
    - Total discount amount given to customers
    """,
    response_description="Store statistics and metrics"
)
async def get_admin_stats():
    """
    Admin endpoint to get store statistics.
    
    Returns comprehensive statistics including sales, items, and discount code information.
    """
    stats = store.get_admin_stats()
    return AdminStats(**stats)


@app.get(
    "/api/admin/orders",
    response_model=dict,
    tags=["Admin"],
    summary="Get all orders",
    description="Retrieve all orders placed in the store. Useful for order management and tracking.",
    response_description="Dictionary containing all orders and total order count"
)
async def get_all_orders():
    """
    Admin endpoint to get all orders.
    
    Returns a list of all orders with their details including items, totals, and discount information.
    """
    return {
        "orders": list(store.orders.values()),
        "total_orders": len(store.orders)
    }


@app.get(
    "/api/admin/discount-codes",
    response_model=dict,
    tags=["Admin"],
    summary="Get all discount codes",
    description="Retrieve all discount codes in the system, including their status (available, used, pending).",
    response_description="Dictionary containing all discount codes and total count"
)
async def get_all_discount_codes():
    """
    Admin endpoint to get all discount codes.
    
    Returns all discount codes with their status, creation date, and usage information.
    """
    return {
        "discount_codes": list(store.discount_codes.values()),
        "total_codes": len(store.discount_codes)
    }


@app.get(
    "/api/discount-codes/available",
    response_model=dict,
    tags=["Discount Codes"],
    summary="Get available discount codes",
    description="""
    Get discount codes that are currently available for use.
    
    **Important:** Discount codes are only available when it's the nth order.
    This endpoint automatically activates a discount code if the next order will be the nth order.
    
    Returns empty list if no codes are available or if it's not the nth order.
    """,
    response_description="Dictionary containing available discount codes and metadata"
)
async def get_available_discount_codes():
    """
    Get available discount codes for checkout.
    
    Returns:
    - **available_codes**: List of discount code strings
    - **has_available**: Boolean indicating if codes are available
    - **should_show**: Boolean indicating if discount section should be shown
    - **next_order**: The order number that will be created next
    - **nth_order**: The nth order value (currently 2)
    - **codes**: Full discount code objects with details
    """
    # Only show discount codes when it's the nth order condition
    should_show = store.should_show_discount_code()
    available_codes = store.get_available_discount_codes() if should_show else []
    
    return {
        "available_codes": [code.code for code in available_codes],
        "has_available": should_show and len(available_codes) > 0,
        "should_show": should_show,
        "next_order": store.order_counter + 1,
        "nth_order": store.nth_order,
        "codes": [code.model_dump() for code in available_codes]
    }

