# Ecommerce API

A FastAPI-based ecommerce API with cart management, checkout functionality, and discount code system.

## Features

- **Client APIs:**
  - Add items to cart
  - View cart
  - Checkout with optional discount code validation

- **Admin APIs:**
  - Generate discount codes (every nth order gets a 10% discount code)
  - View store statistics (items purchased, total amount, discount codes, discount amounts)

## Business Rules

- Every nth order (default: 5) generates a discount code for 10% off
- Discount codes can be used only once before the next one becomes available
- Discount codes apply to the entire order
- In-memory store (data resets on server restart)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ecommerce-api
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```

The API will be available at:
- **API**: http://localhost:8000
- **Swagger UI (Interactive API docs)**: http://localhost:8000/docs
- **ReDoc (Alternative docs)**: http://localhost:8000/redoc
- **OpenAPI Schema (JSON)**: http://localhost:8000/openapi.json

## API Documentation

The API includes comprehensive Swagger/OpenAPI documentation:

- **Swagger UI**: Interactive API documentation with "Try it out" functionality at `/docs`
- **ReDoc**: Beautiful, responsive API documentation at `/redoc`
- **OpenAPI Schema**: Machine-readable API schema at `/openapi.json`

All endpoints are organized into tags:
- **Cart**: Cart management operations
- **Checkout**: Order creation and checkout
- **Discount Codes**: Discount code operations
- **Admin**: Administrative operations

## API Endpoints

### Client Endpoints

#### Add Item to Cart
```http
POST /api/cart/add
Content-Type: application/json

{
  "user_id": "user1",
  "item": {
    "id": "item1",
    "name": "Product 1",
    "price": 10.99,
    "quantity": 2
  }
}
```

#### Get Cart
```http
GET /api/cart/{user_id}
```

#### Checkout
```http
POST /api/checkout
Content-Type: application/json

{
  "user_id": "user1",
  "discount_code": "SAVE10-ABC123"  // Optional
}
```

### Admin Endpoints

#### Generate Discount Code
```http
POST /api/admin/discount/generate
```

Generates a discount code if the nth order condition is satisfied.

#### Get Statistics
```http
GET /api/admin/stats
```

Returns:
- Total items purchased
- Total purchase amount
- List of discount codes
- Total discount amount

#### Get All Orders
```http
GET /api/admin/orders
```

#### Get All Discount Codes
```http
GET /api/admin/discount-codes
```

## Testing

Run the test suite:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=app tests/
```

## Example Usage

### 1. Add items to cart
```bash
curl -X POST "http://localhost:8000/api/cart/add" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user1",
    "item": {
      "id": "item1",
      "name": "Laptop",
      "price": 999.99,
      "quantity": 1
    }
  }'
```

### 2. View cart
```bash
curl "http://localhost:8000/api/cart/user1"
```

### 3. Checkout
```bash
curl -X POST "http://localhost:8000/api/checkout" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user1"
  }'
```

### 4. Checkout with discount code
```bash
curl -X POST "http://localhost:8000/api/checkout" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user1",
    "discount_code": "SAVE10-ABC123"
  }'
```

### 5. Generate discount code (Admin)
```bash
curl -X POST "http://localhost:8000/api/admin/discount/generate"
```

### 6. Get statistics (Admin)
```bash
curl "http://localhost:8000/api/admin/stats"
```

## Project Structure

```
ecommerce-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and routes
│   ├── models.py        # Pydantic models
│   └── store.py         # In-memory store and business logic
├── tests/
│   ├── __init__.py
│   ├── test_api.py      # API endpoint tests
│   └── test_store.py    # Store logic tests
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── .gitignore
```

## Assumptions

- In-memory store (data is lost on server restart)
- Single-threaded operations (production would need thread-safe operations)
- Discount code format: `SAVE10-{8-char-hex}`
- Default nth order: 5 (configurable in Store initialization)

## Future Enhancements

- Database persistence
- User authentication and authorization
- Rate limiting
- Order history per user
- Product catalog management
- Inventory management
- Payment integration
- Email notifications

## License

MIT

