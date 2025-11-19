"""
In-memory store for the ecommerce API.
"""
from typing import Dict, Optional, List
from datetime import datetime
import uuid
from app.models import Cart, Order, DiscountCode, CartItem, DiscountCodeStatus


class Store:
    """
    In-memory store for carts, orders, and discount codes.
    Thread-safe operations would be needed in production.
    """
    
    def __init__(self, nth_order: int = 2):
        """
        Initialize the store.
        
        Args:
            nth_order: Every nth order gets a discount code (default: 2)
        """
        self.carts: Dict[str, Cart] = {}  # user_id -> Cart
        self.orders: Dict[str, Order] = {}  # order_id -> Order
        self.discount_codes: Dict[str, DiscountCode] = {}  # code -> DiscountCode
        self.order_counter: int = 0
        self.nth_order: int = nth_order
        self.used_discount_codes: set = set()  # Track used codes
        
        # Initialize with mock discount codes
        self._initialize_mock_discount_codes()
    
    def _initialize_mock_discount_codes(self):
        """Initialize store with mock discount codes."""
        mock_codes = [
            "SAVE10-WELCOME",
            "SAVE10-SUMMER",
            "SAVE10-FALL2024",
            "SAVE10-HOLIDAY",
            "SAVE10-NEWUSER"
        ]
        
        for code in mock_codes:
            # Start with PENDING status - they'll become available after nth orders
            self.discount_codes[code] = DiscountCode(
                code=code,
                status=DiscountCodeStatus.PENDING
            )
    
    def get_or_create_cart(self, user_id: str) -> Cart:
        """Get existing cart or create a new one for the user."""
        if user_id not in self.carts:
            self.carts[user_id] = Cart(user_id=user_id)
        return self.carts[user_id]
    
    def add_item_to_cart(self, user_id: str, item_id: str, name: str, price: float, quantity: int) -> Cart:
        """
        Add an item to the user's cart.
        
        Args:
            user_id: User identifier
            item_id: Item identifier
            name: Item name
            price: Item price
            quantity: Quantity to add
            
        Returns:
            Updated cart
        """
        cart = self.get_or_create_cart(user_id)
        
        # Check if item already exists in cart
        existing_item = None
        for cart_item in cart.items:
            if cart_item.item_id == item_id:
                existing_item = cart_item
                break
        
        if existing_item:
            # Update quantity
            existing_item.quantity += quantity
        else:
            # Add new item
            cart.items.append(CartItem(
                item_id=item_id,
                name=name,
                price=price,
                quantity=quantity
            ))
        
        cart.updated_at = datetime.now()
        return cart
    
    def get_cart(self, user_id: str) -> Optional[Cart]:
        """Get cart for a user."""
        return self.carts.get(user_id)
    
    def clear_cart(self, user_id: str):
        """Clear the cart after checkout."""
        if user_id in self.carts:
            del self.carts[user_id]
    
    def validate_discount_code(self, code: str) -> tuple[bool, Optional[DiscountCode]]:
        """
        Validate if a discount code is valid and available.
        
        Args:
            code: Discount code to validate
            
        Returns:
            Tuple of (is_valid, discount_code)
        """
        discount_code = self.discount_codes.get(code)
        
        if not discount_code:
            return False, None
        
        if discount_code.status != DiscountCodeStatus.AVAILABLE:
            return False, discount_code
        
        if code in self.used_discount_codes:
            return False, discount_code
        
        return True, discount_code
    
    def use_discount_code(self, code: str, order_id: str):
        """
        Mark a discount code as used.
        
        Args:
            code: Discount code to mark as used
            order_id: Order ID that used the code
        """
        if code in self.discount_codes:
            discount_code = self.discount_codes[code]
            discount_code.status = DiscountCodeStatus.USED
            discount_code.used_at = datetime.now()
            discount_code.used_by_order_id = order_id
            self.used_discount_codes.add(code)
    
    def create_order(self, user_id: str, items: List[CartItem], 
                    discount_code: Optional[str] = None) -> Order:
        """
        Create an order from cart items.
        
        Args:
            user_id: User identifier
            items: List of cart items
            discount_code: Optional discount code
            
        Returns:
            Created order
        """
        # Generate order ID first
        order_id = str(uuid.uuid4())
        
        # Calculate subtotal
        subtotal = sum(item.price * item.quantity for item in items)
        
        # Calculate discount
        discount_amount = 0.0
        if discount_code:
            is_valid, code_obj = self.validate_discount_code(discount_code)
            if is_valid:
                discount_amount = subtotal * (code_obj.discount_percentage / 100)
                self.use_discount_code(discount_code, order_id)
        
        total = subtotal - discount_amount
        
        # Create order
        order = Order(
            id=order_id,
            user_id=user_id,
            items=items,
            subtotal=subtotal,
            discount_code=discount_code if discount_code and discount_amount > 0 else None,
            discount_amount=discount_amount,
            total=total
        )
        
        self.orders[order_id] = order
        self.order_counter += 1
        
        return order
    
    def get_available_discount_codes(self) -> List[DiscountCode]:
        """
        Get list of available discount codes.
        
        Returns:
            List of available discount codes
        """
        return [
            code for code in self.discount_codes.values()
            if code.status == DiscountCodeStatus.AVAILABLE
        ]
    
    def has_available_discount_codes(self) -> bool:
        """
        Check if there are any available discount codes.
        
        Returns:
            True if discount codes are available, False otherwise
        """
        return len(self.get_available_discount_codes()) > 0
    
    def should_show_discount_code(self) -> bool:
        """
        Check if discount code input should be shown.
        Only show when the next order will be the nth order.
        Automatically activates a code if needed.
        
        Returns:
            True if discount code should be shown, False otherwise
        """
        # Check if the next order will be the nth order
        next_order = self.order_counter + 1
        is_nth_order = (next_order % self.nth_order == 0)
        
        if not is_nth_order:
            return False
        
        # If it's the nth order, ensure we have an available code
        # Activate a pending code if none are available
        if not self.has_available_discount_codes():
            # Find a pending mock code to activate
            for code in self.discount_codes.values():
                if code.status == DiscountCodeStatus.PENDING:
                    code.status = DiscountCodeStatus.AVAILABLE
                    break
        
        # Only show if it's the nth order AND we have available codes
        return self.has_available_discount_codes()
    
    def generate_discount_code(self) -> Optional[DiscountCode]:
        """
        Generate/activate a discount code if the nth order condition is satisfied.
        Activates a pending mock code or creates a new one.
        
        Returns:
            DiscountCode if generated, None otherwise
        """
        # Check if we've reached the nth order
        if self.order_counter % self.nth_order == 0 and self.order_counter > 0:
            # Check if there's already an available code
            if self.has_available_discount_codes():
                return None  # Already have an available code
            
            # Find a pending mock code to activate
            for code in self.discount_codes.values():
                if code.status == DiscountCodeStatus.PENDING:
                    code.status = DiscountCodeStatus.AVAILABLE
                    return code
            
            # If no pending codes, generate a new one
            code = f"SAVE10-{uuid.uuid4().hex[:8].upper()}"
            discount_code = DiscountCode(
                code=code,
                status=DiscountCodeStatus.AVAILABLE
            )
            self.discount_codes[code] = discount_code
            return discount_code
        
        return None
    
    def get_admin_stats(self) -> dict:
        """
        Get admin statistics.
        
        Returns:
            Dictionary with statistics
        """
        total_items = sum(
            sum(item.quantity for item in order.items)
            for order in self.orders.values()
        )
        
        total_amount = sum(order.total for order in self.orders.values())
        
        total_discount = sum(order.discount_amount for order in self.orders.values())
        
        discount_codes_list = list(self.discount_codes.values())
        
        return {
            "total_items_purchased": total_items,
            "total_purchase_amount": total_amount,
            "discount_codes": discount_codes_list,
            "total_discount_amount": total_discount
        }


# Global store instance
store = Store(nth_order=2)

