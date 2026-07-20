import json
import os
from collections import deque
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


class OrderStatusNode:
    """Node for storing one status update in a linked list."""

    def __init__(self, status: str, timestamp: str) -> None:
        self.status = status
        self.timestamp = timestamp
        self.next: Optional["OrderStatusNode"] = None


class Order:
    """Represents one order and its status history."""

    def __init__(
        self,
        order_id: str,
        customer_id: str,
        restaurant_id: str,
        items: List[Dict[str, Any]],
        total_amount: float,
        agent_id: str = "",
        status_history: Optional[List[Dict[str, str]]] = None,
    ) -> None:
        self.order_id = order_id
        self.customer_id = customer_id
        self.restaurant_id = restaurant_id
        self.items = items
        self.total_amount = round(float(total_amount), 2)
        self.agent_id = agent_id
        self.status_head: Optional[OrderStatusNode] = None
        self.status_tail: Optional[OrderStatusNode] = None

        if status_history:
            for entry in status_history:
                self.add_status(entry.get("status", "Unknown"), entry.get("time", ""))

    def add_status(self, status: str, timestamp: Optional[str] = None) -> None:
        """Append a new status update to the linked list."""
        if not status.strip():
            return

        if timestamp is None:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        node = OrderStatusNode(status.strip(), timestamp)
        if self.status_head is None:
            self.status_head = node
            self.status_tail = node
        else:
            self.status_tail.next = node
            self.status_tail = node

    def get_status_history(self) -> List[Dict[str, str]]:
        """Return the status history as a list of dictionaries."""
        history: List[Dict[str, str]] = []
        current = self.status_head
        while current is not None:
            history.append({"status": current.status, "time": current.timestamp})
            current = current.next
        return history

    def to_dict(self) -> Dict[str, Any]:
        """Convert the order to the JSON-compatible dictionary format."""
        return {
            "order_id": self.order_id,
            "customer_id": self.customer_id,
            "restaurant_id": self.restaurant_id,
            "items": self.items,
            "total_amount": self.total_amount,
            "agent_id": self.agent_id,
            "status_history": self.get_status_history(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Order":
        """Rebuild an Order object from persisted JSON data."""
        return cls(
            order_id=str(data.get("order_id", "")),
            customer_id=str(data.get("customer_id", "")),
            restaurant_id=str(data.get("restaurant_id", "")),
            items=list(data.get("items", [])),
            total_amount=float(data.get("total_amount", 0.0)),
            agent_id=str(data.get("agent_id", "")),
            status_history=list(data.get("status_history", [])),
        )


class Cart:
    """A stack-like cart for storing selected menu items or combo offers."""

    def __init__(
        self,
        menu_items: Optional[Dict[Any, Any]] = None,
        combo_offers: Optional[Dict[Any, Tuple[str, List[Any]]]] = None,
    ) -> None:
        self.menu_items = menu_items or {}
        self.combo_offers = combo_offers or {}
        self.items: List[Dict[str, Any]] = []
        self.combo_discount = 0.05

    def add_item(self, item_code: Any, quantity: int = 1, is_combo: bool = False) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Add a menu item or combo to the cart."""
        if quantity <= 0:
            return False, "Invalid quantity.", None

        if is_combo:
            if item_code not in self.combo_offers:
                return False, "Invalid combo offer.", None
            combo_name, item_codes = self.combo_offers[item_code]
            original = self._combo_original_price(item_codes)
            final = self._combo_final_price(item_codes)
            entry = {
                "item_id": item_code,
                "name": combo_name,
                "quantity": quantity,
                "is_combo": True,
                "original_price": round(float(original) * quantity, 2),
                "price": round(float(final) * quantity, 2),
            }
        else:
            if item_code not in self.menu_items:
                return False, "Invalid menu item.", None
            menu_item = self.menu_items[item_code]
            if isinstance(menu_item, dict):
                name = str(menu_item.get("name", item_code))
                unit_price = float(menu_item.get("price", 0.0))
            else:
                name = str(menu_item[0])
                unit_price = float(menu_item[1])

            entry = {
                "item_id": item_code,
                "name": name,
                "quantity": quantity,
                "is_combo": False,
                "original_price": round(unit_price * quantity, 2),
                "price": round(unit_price * quantity, 2),
            }

        self.items.append(entry)
        return True, "Item added to cart.", entry

    def remove_last_item(self) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Remove the most recently added cart entry."""
        if not self.items:
            return False, "Cart is empty.", None
        removed = self.items.pop()
        return True, "Last item removed.", removed

    def clear_cart(self) -> None:
        """Clear all entries from the cart."""
        self.items.clear()

    def view_cart(self) -> List[Dict[str, Any]]:
        """Return the current cart contents."""
        return list(self.items)

    def checkout(self) -> Tuple[float, float]:
        """Return the original and final total values for the cart."""
        original_total = 0.0
        final_total = 0.0
        for entry in self.items:
            original_total += float(entry.get("original_price", 0.0))
            final_total += float(entry.get("price", 0.0))
        return round(original_total, 2), round(final_total, 2)

    def _combo_original_price(self, item_codes: List[Any]) -> float:
        """Calculate the pre-discount price of a combo."""
        total = 0.0
        for item_code in item_codes:
            if item_code in self.menu_items:
                menu_item = self.menu_items[item_code]
                if isinstance(menu_item, dict):
                    total += float(menu_item.get("price", 0.0))
                else:
                    total += float(menu_item[1])
        return total

    def _combo_final_price(self, item_codes: List[Any]) -> float:
        """Calculate the discounted combo price."""
        original = self._combo_original_price(item_codes)
        return round(original * (1 - self.combo_discount), 2)


class OrderManager:
    """Manage orders, queue behavior, and persisted order history."""

    def __init__(
        self,
        menu_items: Optional[Dict[Any, Any]] = None,
        combo_offers: Optional[Dict[Any, Tuple[str, List[Any]]]] = None,
        valid_restaurant_ids: Optional[set] = None,
        file_path: Optional[str] = None,
    ) -> None:
        self.file_path = file_path or os.path.join(os.path.dirname(__file__), "orders.json")
        self.menu_items = menu_items or {}
        self.combo_offers = combo_offers or {}
        self.valid_restaurant_ids = set(valid_restaurant_ids or [])
        self.orders: Dict[str, Order] = self.load_orders()
        self.kitchen_queue: deque[Order] = deque()
        self.cart = Cart(self.menu_items, self.combo_offers)

    def load_orders(self) -> Dict[str, Order]:
        """Load orders from JSON.

        Time Complexity: O(n)
        Space Complexity: O(n)
        """
        if not os.path.exists(self.file_path):
            return {}

        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                content = file.read().strip()
            if not content:
                return {}
            data = json.loads(content)
            if not isinstance(data, dict):
                return {}
        except (FileNotFoundError, json.JSONDecodeError, TypeError, ValueError):
            return {}

        orders: Dict[str, Order] = {}
        for order_id, order_data in data.items():
            if not isinstance(order_data, dict):
                continue
            try:
                order = Order.from_dict(order_data)
            except (TypeError, ValueError):
                continue
            orders[order_id] = order
        return orders

    def save_orders(self) -> None:
        """Persist orders to JSON.

        Time Complexity: O(n)
        Space Complexity: O(n)
        """
        payload = {order_id: order.to_dict() for order_id, order in self.orders.items()}
        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, indent=4)
            file.write("\n")

    def generate_order_id(self) -> str:
        """Create a new unique order ID."""
        if not self.orders:
            return "OD001"

        numbers: List[int] = []
        for order_id in self.orders.keys():
            if isinstance(order_id, str) and order_id.startswith("OD"):
                numeric_part = order_id[2:]
                if numeric_part.isdigit():
                    numbers.append(int(numeric_part))

        next_number = max(numbers) + 1 if numbers else 1
        return f"OD{next_number:03d}"

    def enqueue_order(self, order: Order) -> None:
        """Add an order to the kitchen queue."""
        self.kitchen_queue.append(order)

    def dequeue_order(self) -> Optional[Order]:
        """Remove and return the next order from the kitchen queue."""
        if not self.kitchen_queue:
            return None
        return self.kitchen_queue.popleft()

    def peek_next_order(self) -> Optional[Order]:
        """Peek at the next order in the queue without removing it."""
        if not self.kitchen_queue:
            return None
        return self.kitchen_queue[0]

    def place_order(
        self,
        customer_id: str,
        restaurant_id: str,
        items: Optional[List[Dict[str, Any]]] = None,
        order_id: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[Order]]:
        """Place a new order after validating the cart and inputs."""
        if not customer_id or not str(customer_id).strip():
            return False, "Invalid customer.", None
        if not restaurant_id or not str(restaurant_id).strip():
            return False, "Invalid restaurant.", None
        if self.valid_restaurant_ids and restaurant_id not in self.valid_restaurant_ids:
            return False, "Invalid restaurant.", None

        cart_items = list(items or self.cart.view_cart())
        if not cart_items:
            return False, "Empty cart.", None

        if order_id and order_id in self.orders:
            return False, "Duplicate order.", None

        validated_items: List[Dict[str, Any]] = []
        for entry in cart_items:
            if not isinstance(entry, dict):
                return False, "Missing item.", None
            item_id = entry.get("item_id")
            quantity = entry.get("quantity", 1)
            if item_id is None:
                return False, "Missing item.", None
            if not isinstance(quantity, int) or quantity <= 0:
                return False, "Invalid quantity.", None
            if not entry.get("is_combo", False):
                if item_id not in self.menu_items:
                    return False, "Invalid menu item.", None
            else:
                if item_id not in self.combo_offers:
                    return False, "Invalid menu item.", None
            validated_items.append({"item_id": item_id, "quantity": quantity})

        original_total, final_total = self.cart.checkout() if not items else self._calculate_total(cart_items)
        final_order_id = order_id or self.generate_order_id()
        order = Order(
            order_id=final_order_id,
            customer_id=str(customer_id).strip(),
            restaurant_id=str(restaurant_id).strip(),
            items=validated_items,
            total_amount=final_total,
        )
        order.add_status("Placed")
        self.orders[final_order_id] = order
        self.enqueue_order(order)
        self.save_orders()
        return True, "Order placed successfully.", order

    def cancel_order(self, order_id: str) -> Tuple[bool, str, Optional[Order]]:
        """Cancel an existing order and record the status change."""
        order = self.orders.get(order_id)
        if order is None:
            return False, "Order not found.", None
        order.add_status("Cancelled")
        self.save_orders()
        return True, "Order cancelled.", order

    def update_order_status(self, order_id: str, new_status: str) -> Tuple[bool, str, Optional[Order]]:
        """Update the status of an order in the linked list."""
        order = self.orders.get(order_id)
        if order is None:
            return False, "Order not found.", None
        if not new_status.strip():
            return False, "Invalid status.", None
        order.add_status(new_status.strip())
        self.save_orders()
        return True, "Status updated.", order

    def get_order(self, order_id: str) -> Optional[Order]:
        """Return a specific order by ID."""
        return self.orders.get(order_id)

    def get_all_orders(self) -> List[Order]:
        """Return all orders."""
        return list(self.orders.values())

    def get_order_history(self, order_id: str) -> List[Dict[str, str]]:
        """Return the status history for an order."""
        order = self.orders.get(order_id)
        if order is None:
            return []
        return order.get_status_history()

    def _calculate_total(self, items: List[Dict[str, Any]]) -> Tuple[float, float]:
        """Calculate original and discounted totals from a list of cart entries."""
        original_total = 0.0
        final_total = 0.0
        for entry in items:
            item_id = entry.get("item_id")
            quantity = entry.get("quantity", 1)
            if entry.get("is_combo", False):
                combo_name, item_codes = self.combo_offers[item_id]
                original_total += self._combo_original_price(item_codes) * quantity
                final_total += self._combo_final_price(item_codes) * quantity
            else:
                menu_item = self.menu_items[item_id]
                if isinstance(menu_item, dict):
                    price = float(menu_item.get("price", 0.0))
                else:
                    price = float(menu_item[1])
                original_total += price * quantity
                final_total += price * quantity
        return round(original_total, 2), round(final_total, 2)

    def _combo_original_price(self, item_codes: List[Any]) -> float:
        total = 0.0
        for item_code in item_codes:
            menu_item = self.menu_items[item_code]
            if isinstance(menu_item, dict):
                total += float(menu_item.get("price", 0.0))
            else:
                total += float(menu_item[1])
        return total

    def _combo_final_price(self, item_codes: List[Any]) -> float:
        original = self._combo_original_price(item_codes)
        return round(original * (1 - self.cart.combo_discount), 2)


def _build_sample_menu() -> Dict[Any, Any]:
    """Provide a small sample menu for temporary CLI testing."""
    return {
        "B1": {"name": "Burger", "price": 120.0},
        "P1": {"name": "Pizza", "price": 250.0},
        "F1": {"name": "Fries", "price": 80.0},
        "C1": {"name": "Coke", "price": 50.0},
        "S1": {"name": "Sandwich", "price": 150.0},
    }


def _build_sample_combos() -> Dict[Any, Tuple[str, List[Any]]]:
    """Provide sample combo offers for temporary CLI testing."""
    return {
        "COMBO1": ("Burger + Coke Combo", ["B1", "C1"]),
        "COMBO2": ("Fries + Coke Combo", ["F1", "C1"]),
    }


def _print_cart(cart_entries: List[Dict[str, Any]]) -> None:
    """Render the cart contents for the CLI."""
    if not cart_entries:
        print("Cart is empty.")
        return
    for entry in cart_entries:
        label = "[COMBO]" if entry.get("is_combo") else ""
        print(f"{entry['name']} {label} x{entry['quantity']} - Rs.{entry['price']}")


def _print_orders(orders: List[Order]) -> None:
    """Render a list of orders for the CLI."""
    if not orders:
        print("No orders found.")
        return
    for order in orders:
        print(f"{order.order_id} | Customer: {order.customer_id} | Restaurant: {order.restaurant_id} | Total: Rs.{order.total_amount}")


def _print_history(history: List[Dict[str, str]]) -> None:
    """Render the order history for the CLI."""
    if not history:
        print("No status history yet.")
        return
    for entry in history:
        print(f"{entry['time']} | {entry['status']}")


def main() -> None:
    """Temporary console-driven test interface for the order engine."""
    manager = OrderManager(
        menu_items=_build_sample_menu(),
        combo_offers=_build_sample_combos(),
        valid_restaurant_ids={"R001"},
    )

    while True:
        print("\n===========================")
        print("FOOD EXPRESS ORDER MODULE")
        print("===========================")
        print("1 Add Item")
        print("2 Remove Last Item")
        print("3 View Cart")
        print("4 Checkout")
        print("5 View Orders")
        print("6 Update Status")
        print("7 View Order History")
        print("8 Exit")

        choice = input("\nSelect an option: ").strip()

        try:
            if choice == "1":
                item_code = input("Item or combo code: ").strip()
                quantity = int(input("Quantity: ").strip())
                is_combo = item_code.startswith("COMBO")
                success, message, _ = manager.cart.add_item(item_code, quantity, is_combo=is_combo)
                print(message if success else f"Error: {message}")

            elif choice == "2":
                success, message, _ = manager.cart.remove_last_item()
                print(message if success else f"Error: {message}")

            elif choice == "3":
                _print_cart(manager.cart.view_cart())

            elif choice == "4":
                customer_id = input("Customer ID: ").strip()
                restaurant_id = input("Restaurant ID: ").strip()
                success, message, order = manager.place_order(customer_id, restaurant_id)
                print(message if success else f"Error: {message}")
                if order is not None:
                    print(f"Order placed: {order.order_id}")

            elif choice == "5":
                _print_orders(manager.get_all_orders())

            elif choice == "6":
                order_id = input("Order ID: ").strip()
                status = input("New status: ").strip()
                success, message, _ = manager.update_order_status(order_id, status)
                print(message if success else f"Error: {message}")

            elif choice == "7":
                order_id = input("Order ID: ").strip()
                _print_history(manager.get_order_history(order_id))

            elif choice == "8":
                print("Exiting...")
                break

            else:
                print("Invalid choice.")
        except Exception as error:
            print(f"Unexpected error: {error}")


if __name__ == "__main__":
    main()