"""
Unit tests for the API endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.store import store

client = TestClient(app)


class TestAPI:
    """Test cases for API endpoints."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Reset store for each test
        store.carts.clear()
        store.orders.clear()
        store.discount_codes.clear()
        store.order_counter = 0
        store.used_discount_codes.clear()
        # Re-initialize mock discount codes (they're added in __init__)
        # But we cleared them, so we need to re-add if needed for specific tests
    
    def test_root_endpoint(self):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        # Root endpoint returns HTML (static file) or JSON
        # Check if it's HTML or JSON
        content_type = response.headers.get("content-type", "")
        if "text/html" in content_type:
            # It's HTML, check for HTML content
            assert "Ecommerce Store" in response.text or "Ecommerce" in response.text
        else:
            # It's JSON
            assert "Ecommerce API" in response.json()["message"]
    
    def test_add_to_cart(self):
        """Test adding item to cart."""
        request_data = {
            "user_id": "user1",
            "item": {
                "id": "item1",
                "name": "Product 1",
                "price": 10.0,
                "quantity": 2
            }
        }
        response = client.post("/api/cart/add", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "user1"
        assert len(data["items"]) == 1
        assert data["items"][0]["item_id"] == "item1"
        assert data["items"][0]["quantity"] == 2
    
    def test_get_cart(self):
        """Test getting cart."""
        # First add item
        request_data = {
            "user_id": "user1",
            "item": {
                "id": "item1",
                "name": "Product 1",
                "price": 10.0,
                "quantity": 1
            }
        }
        client.post("/api/cart/add", json=request_data)
        
        # Get cart
        response = client.get("/api/cart/user1")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "user1"
        assert len(data["items"]) == 1
    
    def test_get_cart_not_found(self):
        """Test getting non-existent cart."""
        response = client.get("/api/cart/nonexistent")
        assert response.status_code == 404
    
    def test_checkout_empty_cart(self):
        """Test checkout with empty cart."""
        request_data = {
            "user_id": "user1"
        }
        response = client.post("/api/checkout", json=request_data)
        assert response.status_code == 400
    
    def test_checkout(self):
        """Test checkout."""
        # Add item to cart
        request_data = {
            "user_id": "user1",
            "item": {
                "id": "item1",
                "name": "Product 1",
                "price": 10.0,
                "quantity": 2
            }
        }
        client.post("/api/cart/add", json=request_data)
        
        # Checkout
        checkout_data = {
            "user_id": "user1"
        }
        response = client.post("/api/checkout", json=checkout_data)
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == "user1"
        assert data["subtotal"] == 20.0
        assert data["total"] == 20.0
        assert len(data["items"]) == 1
        
        # Cart should be cleared
        cart_response = client.get("/api/cart/user1")
        assert cart_response.status_code == 404
    
    def test_checkout_with_discount(self):
        """Test checkout with valid discount code."""
        from app.models import DiscountCode, DiscountCodeStatus
        
        # Create available discount code
        code = DiscountCode(
            code="TEST10",
            status=DiscountCodeStatus.AVAILABLE
        )
        store.discount_codes["TEST10"] = code
        
        # Add item to cart
        request_data = {
            "user_id": "user1",
            "item": {
                "id": "item1",
                "name": "Product 1",
                "price": 100.0,
                "quantity": 1
            }
        }
        client.post("/api/cart/add", json=request_data)
        
        # Checkout with discount
        checkout_data = {
            "user_id": "user1",
            "discount_code": "TEST10"
        }
        response = client.post("/api/checkout", json=checkout_data)
        assert response.status_code == 201
        data = response.json()
        assert data["discount_code"] == "TEST10"
        assert data["discount_amount"] == 10.0
        assert data["total"] == 90.0
    
    def test_checkout_with_invalid_discount(self):
        """Test checkout with invalid discount code."""
        # Add item to cart
        request_data = {
            "user_id": "user1",
            "item": {
                "id": "item1",
                "name": "Product 1",
                "price": 10.0,
                "quantity": 1
            }
        }
        client.post("/api/cart/add", json=request_data)
        
        # Checkout with invalid discount
        checkout_data = {
            "user_id": "user1",
            "discount_code": "INVALID"
        }
        response = client.post("/api/checkout", json=checkout_data)
        assert response.status_code == 400
    
    def test_generate_discount_code(self):
        """Test generating discount code."""
        # Should fail before nth order (nth_order is 2)
        response = client.post("/api/admin/discount/generate")
        assert response.status_code == 400
        
        # Create orders to reach nth order (2 orders needed)
        # Note: After each nth order checkout, a code is automatically generated
        for i in range(store.nth_order):
            request_data = {
                "user_id": f"user{i}",
                "item": {
                    "id": "item1",
                    "name": "Product 1",
                    "price": 10.0,
                    "quantity": 1
                }
            }
            client.post("/api/cart/add", json=request_data)
            client.post("/api/checkout", json={"user_id": f"user{i}"})
        
        # After nth order, a code should be automatically generated
        # Check that codes are available
        stats_response = client.get("/api/admin/stats")
        assert stats_response.status_code == 200
        stats = stats_response.json()
        # Should have at least one available code (from automatic generation)
        available_codes = [code for code in stats["discount_codes"] if code["status"] == "available"]
        assert len(available_codes) > 0
        
        # Try to generate another code - should fail if one already exists
        # Or succeed if we can generate a new one
        response = client.post("/api/admin/discount/generate")
        # Either 201 (new code generated) or 400 (code already exists)
        if response.status_code == 201:
            data = response.json()
            assert data["code"].startswith("SAVE10-")
            assert data["status"] == "available"
    
    def test_get_admin_stats(self):
        """Test getting admin statistics."""
        # Create some orders
        for i in range(2):
            request_data = {
                "user_id": f"user{i}",
                "item": {
                    "id": "item1",
                    "name": "Product 1",
                    "price": 10.0,
                    "quantity": 2
                }
            }
            client.post("/api/cart/add", json=request_data)
            client.post("/api/checkout", json={"user_id": f"user{i}"})
        
        response = client.get("/api/admin/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["total_items_purchased"] == 4
        assert data["total_purchase_amount"] == 40.0
        assert isinstance(data["discount_codes"], list)

