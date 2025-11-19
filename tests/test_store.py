"""
Unit tests for the store module.
"""
import pytest
from app.store import Store
from app.models import DiscountCodeStatus


class TestStore:
    """Test cases for Store class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.store = Store(nth_order=3)  # Use 3 for easier testing
        # Clear mock discount codes for testing
        self.store.discount_codes.clear()
    
    def test_get_or_create_cart(self):
        """Test cart creation and retrieval."""
        user_id = "user1"
        cart = self.store.get_or_create_cart(user_id)
        assert cart.user_id == user_id
        assert len(cart.items) == 0
        
        # Get existing cart
        cart2 = self.store.get_or_create_cart(user_id)
        assert cart2 == cart
    
    def test_add_item_to_cart(self):
        """Test adding items to cart."""
        user_id = "user1"
        cart = self.store.add_item_to_cart(user_id, "item1", "Product 1", 10.0, 2)
        assert len(cart.items) == 1
        assert cart.items[0].item_id == "item1"
        assert cart.items[0].quantity == 2
        
        # Add same item again
        cart = self.store.add_item_to_cart(user_id, "item1", "Product 1", 10.0, 1)
        assert len(cart.items) == 1
        assert cart.items[0].quantity == 3
        
        # Add different item
        cart = self.store.add_item_to_cart(user_id, "item2", "Product 2", 20.0, 1)
        assert len(cart.items) == 2
    
    def test_validate_discount_code(self):
        """Test discount code validation."""
        from app.models import DiscountCode
        
        # Non-existent code
        is_valid, code = self.store.validate_discount_code("INVALID")
        assert not is_valid
        assert code is None
        
        # Create a code
        code_obj = DiscountCode(
            code="TEST",
            status=DiscountCodeStatus.AVAILABLE
        )
        self.store.discount_codes["TEST"] = code_obj
        
        is_valid, code = self.store.validate_discount_code("TEST")
        assert is_valid
    
    def test_create_order(self):
        """Test order creation."""
        from app.models import CartItem
        
        user_id = "user1"
        items = [
            CartItem(item_id="item1", name="Product 1", price=10.0, quantity=2),
            CartItem(item_id="item2", name="Product 2", price=20.0, quantity=1)
        ]
        
        order = self.store.create_order(user_id, items)
        assert order.user_id == user_id
        assert order.subtotal == 40.0  # 10*2 + 20*1
        assert order.total == 40.0
        assert order.id in self.store.orders
    
    def test_create_order_with_discount(self):
        """Test order creation with discount code."""
        from app.models import CartItem, DiscountCode
        
        # Create available discount code
        code = DiscountCode(
            code="TEST10",
            status=DiscountCodeStatus.AVAILABLE
        )
        self.store.discount_codes["TEST10"] = code
        
        user_id = "user1"
        items = [
            CartItem(item_id="item1", name="Product 1", price=100.0, quantity=1)
        ]
        
        order = self.store.create_order(user_id, items, discount_code="TEST10")
        assert order.discount_code == "TEST10"
        assert order.discount_amount == 10.0  # 10% of 100
        assert order.total == 90.0
    
    def test_generate_discount_code(self):
        """Test discount code generation."""
        from app.models import CartItem
        
        # No code before nth order
        code = self.store.generate_discount_code()
        assert code is None
        
        # Create orders to reach nth order
        items = [CartItem(item_id="item1", name="Product 1", price=10.0, quantity=1)]
        for i in range(3):
            self.store.create_order(f"user{i}", items)
        
        # Should generate code after 3rd order
        code = self.store.generate_discount_code()
        assert code is not None
        assert code.status == DiscountCodeStatus.AVAILABLE
        assert code.code.startswith("SAVE10-")
    
    def test_get_admin_stats(self):
        """Test admin statistics."""
        from app.models import CartItem, DiscountCode
        
        # Create some orders
        items = [CartItem(item_id="item1", name="Product 1", price=10.0, quantity=2)]
        self.store.create_order("user1", items)
        
        # Create discount code
        code = DiscountCode(code="TEST10", status=DiscountCodeStatus.AVAILABLE)
        self.store.discount_codes["TEST10"] = code
        
        stats = self.store.get_admin_stats()
        assert stats["total_items_purchased"] == 2
        assert stats["total_purchase_amount"] == 20.0
        # Account for mock discount codes (cleared in setup) + the test code
        assert len(stats["discount_codes"]) == 1
        assert stats["total_discount_amount"] == 0.0

