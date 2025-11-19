# Quick Start Guide

## Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

## Running the Application

**Option 1: Using the run script**
```bash
./run.sh
```

**Option 2: Using uvicorn directly**
```bash
uvicorn app.main:app --reload
```

## Access Points

- **UI**: http://localhost:8000
- **API Docs/Swagger**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **API Base URL**: http://localhost:8000/api

## Testing

Run the test suite:
```bash
pytest tests/ -v
```

## Example Workflow

1. **Add items to cart:**
   - Go to the "Shop" tab in the UI
   - Fill in item details and click "Add to Cart"

2. **View cart:**
   - Go to the "Cart" tab
   - Enter your user ID and click "Load Cart"

3. **Checkout:**
   - In the Cart tab, optionally enter a discount code
   - Click "Checkout"

4. **View orders:**
   - Go to the "Orders" tab
   - Click "Load All Orders"

5. **Admin functions:**
   - Go to the "Admin" tab
   - View statistics
   - Generate discount codes (after every 5th order)

## API Testing with curl

### Add to Cart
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

### Get Cart
```bash
curl "http://localhost:8000/api/cart/user1"
```

### Checkout
```bash
curl -X POST "http://localhost:8000/api/checkout" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user1",
    "discount_code": "SAVE10-ABC123"
  }'
```

### Generate Discount Code (Admin)
```bash
curl -X POST "http://localhost:8000/api/admin/discount/generate"
```

### Get Statistics (Admin)
```bash
curl "http://localhost:8000/api/admin/stats"
```

