import os
from typing import Any, Dict, List, Optional

from auth.auth_manager import AuthManager
from catalog.restaurant_manager import RestaurantManager
from delivery.delivery_manager import DeliveryManager
from orders.order_engine import OrderManager


BASE_DIR = os.path.dirname(__file__)


def prompt_text(prompt: str) -> str:
    """Read a non-empty text input."""
    value = input(prompt).strip()
    while not value:
        print("Value cannot be empty.")
        value = input(prompt).strip()
    return value


def prompt_password(prompt: str) -> str:
    """Read a password input."""
    return input(prompt).strip()


def prompt_int(prompt: str, minimum: int = 0) -> int:
    """Read an integer input with a minimum value."""
    while True:
        try:
            value = int(input(prompt).strip())
            if value >= minimum:
                return value
            print("Value must be at least the minimum.")
        except ValueError:
            print("Please enter a valid integer.")


def print_header(title: str) -> None:
    """Display a formatted header."""
    print("\n" + "=" * 42)
    print(title.center(42))
    print("=" * 42)


def print_restaurants(restaurants: List[Dict[str, Any]]) -> None:
    """Display a list of restaurants."""
    if not restaurants:
        print("No restaurants found.")
        return
    print("\nRestaurants:")
    for restaurant in restaurants:
        print(
            f"{restaurant['restaurant_id']} | {restaurant['name']} | "
            f"{restaurant['cuisine']} | Rating: {restaurant['rating']}"
        )


def print_menu_items(items: List[Dict[str, Any]]) -> None:
    """Display a list of menu items."""
    if not items:
        print("No menu items found.")
        return
    print("\nMenu:")
    for item in items:
        veg_label = "Veg" if item.get("veg") else "Non-Veg"
        print(
            f"{item['item_id']} | {item['name']} | ₹{item['price']} | "
            f"{veg_label} | {item['category']}"
        )


def print_users(users: List[Dict[str, Any]]) -> None:
    """Display a list of users."""
    if not users:
        print("No users found.")
        return
    print("\nUsers:")
    for user in users:
        print(f"{user['user_id']} | {user['name']} | {user['email']} | {user['role']}")


def print_orders(orders: List[Any]) -> None:
    """Display a list of orders."""
    if not orders:
        print("No orders found.")
        return
    print("\nOrders:")
    for order in orders:
        history = order.get_status_history()
        status = history[-1]["status"] if history else "Placed"
        print(f"{order.order_id} | Customer: {order.customer_id} | Total: Rs.{order.total_amount} | Status: {status}")


def build_order_menu_items(catalog: RestaurantManager, restaurant_id: str) -> Dict[str, Dict[str, Any]]:
    """Build a menu mapping compatible with the order manager for a selected restaurant."""
    restaurant = catalog.get_restaurant_by_id(restaurant_id)
    if restaurant is None:
        return {}

    menu_items: Dict[str, Dict[str, Any]] = {}
    for item in catalog.view_menu(restaurant_id):
        menu_items[item["item_id"]] = {
            "name": item["name"],
            "price": float(item["price"]),
        }
    return menu_items


def start(auth: AuthManager, catalog: RestaurantManager, orders: OrderManager, delivery: DeliveryManager) -> None:
    """Display the welcome screen and route to auth actions."""
    while True:
        print_header("FOOD EXPRESS")
        print("1. Register")
        print("2. Login")
        print("3. Exit")
        choice = input("\nSelect an option: ").strip()

        try:
            if choice == "1":
                register_menu(auth)
            elif choice == "2":
                user = login_menu(auth)
                if user is None:
                    continue
                role = str(user.get("role", "")).lower()
                if role == "customer":
                    customer_dashboard(auth, catalog, orders, delivery)
                elif role == "owner":
                    owner_dashboard(auth, catalog)
                elif role == "agent":
                    delivery_dashboard(auth, delivery)
                elif role == "admin":
                    admin_dashboard(auth, catalog, orders, delivery)
                else:
                    print("Unknown role.")
            elif choice == "3":
                print("Goodbye!")
                break
            else:
                print("Invalid choice.")
        except Exception as error:
            print(f"Unexpected error: {error}")


def register_menu(auth: AuthManager) -> None:
    """Register a new account."""
    print_header("REGISTER")
    print("1. Customer")
    print("2. Restaurant Owner")
    print("3. Delivery Agent")
    print("4. Admin")
    role_choice = input("\nSelect role: ").strip()

    role_map = {"1": "customer", "2": "owner", "3": "agent", "4": "admin"}
    role = role_map.get(role_choice)
    if role is None:
        print("Invalid role selection.")
        return

    name = prompt_text("Name: ")
    email = prompt_text("Email: ")
    password = prompt_password("Password: ")

    extra_kwargs: Dict[str, Any] = {}
    if role == "agent":
        extra_kwargs["zone_id"] = prompt_text("Zone ID: ")

    success, message, _ = auth.register_user(name, email, password, role, **extra_kwargs)
    print(message if success else f"Error: {message}")


def login_menu(auth: AuthManager) -> Optional[Dict[str, Any]]:
    """Authenticate and start a session."""
    print_header("LOGIN")
    email = prompt_text("Email: ")
    password = prompt_password("Password: ")
    success, message, user = auth.login(email, password)
    print(message if success else f"Error: {message}")
    return user if success else None


def customer_dashboard(auth: AuthManager, catalog: RestaurantManager, orders: OrderManager, delivery: DeliveryManager) -> None:
    """Provide the customer-facing experience."""
    while True:
        print_header("CUSTOMER DASHBOARD")
        print("1. View Restaurants")
        print("2. Search Restaurant")
        print("3. View Restaurant Menu")
        print("4. Add Item to Cart")
        print("5. Remove Last Item")
        print("6. View Cart")
        print("7. Checkout")
        print("8. Track Orders")
        print("9. Logout")
        choice = input("\nSelect an option: ").strip()

        try:
            current_user = auth.get_current_user()
            if current_user is None:
                print("Please log in first.")
                break

            if choice == "1":
                print_restaurants(catalog.view_restaurants())
            elif choice == "2":
                keyword = prompt_text("Search keyword: ")
                print_restaurants(catalog.search_restaurant(keyword))
            elif choice == "3":
                restaurant_id = prompt_text("Restaurant ID: ")
                restaurant = catalog.get_restaurant_by_id(restaurant_id)
                if restaurant is None:
                    print("Invalid restaurant ID.")
                else:
                    print_menu_items(catalog.view_menu(restaurant_id))
            elif choice == "4":
                restaurant_id = prompt_text("Restaurant ID: ")
                restaurant = catalog.get_restaurant_by_id(restaurant_id)
                if restaurant is None:
                    print("Invalid restaurant ID.")
                    continue
                orders.menu_items = build_order_menu_items(catalog, restaurant_id)
                orders.combo_offers = {}
                orders.cart.menu_items = orders.menu_items
                orders.cart.combo_offers = orders.combo_offers
                print_menu_items(catalog.view_menu(restaurant_id))
                item_id = prompt_text("Menu Item ID: ")
                quantity = prompt_int("Quantity: ", minimum=1)
                success, message, _ = orders.cart.add_item(item_id, quantity, is_combo=False)
                print(message if success else f"Error: {message}")
            elif choice == "5":
                success, message, _ = orders.cart.remove_last_item()
                print(message if success else f"Error: {message}")
            elif choice == "6":
                cart_items = orders.cart.view_cart()
                if not cart_items:
                    print("Cart is empty.")
                else:
                    for entry in cart_items:
                        print(f"{entry['name']} x{entry['quantity']} - Rs.{entry['price']}")
            elif choice == "7":
                restaurant_id = prompt_text("Restaurant ID: ")
                restaurant = catalog.get_restaurant_by_id(restaurant_id)
                if restaurant is None:
                    print("Invalid restaurant ID.")
                    continue
                if not orders.cart.view_cart():
                    print("Cart is empty. Nothing to checkout.")
                    continue

                orders.menu_items = build_order_menu_items(catalog, restaurant_id)
                orders.combo_offers = {}
                orders.cart.menu_items = orders.menu_items
                orders.cart.combo_offers = orders.combo_offers
                orders.valid_restaurant_ids = {entry["restaurant_id"] for entry in catalog.view_restaurants()}

                success, message, order = orders.place_order(current_user["user_id"], restaurant_id)
                if success and order is not None:
                    print("Order placed successfully.")
                    delivery.assign_delivery_for_order(order.order_id, restaurant["zone_id"])
                    orders.cart.clear_cart()
                    print(f"Order ID: {order.order_id}")
                else:
                    print(f"Error: {message}")
            elif choice == "8":
                track_order_flow(orders)
            elif choice == "9":
                logout_result = auth.logout()
                print(logout_result[1] if logout_result[0] else f"Error: {logout_result[1]}")
                break
            else:
                print("Invalid choice.")
        except Exception as error:
            print(f"Unexpected error: {error}")


def owner_dashboard(auth: AuthManager, catalog: RestaurantManager) -> None:
    """Provide the restaurant owner experience."""
    while True:
        print_header("OWNER DASHBOARD")
        print("1. Add Restaurant")
        print("2. Update Restaurant")
        print("3. Delete Restaurant")
        print("4. View My Restaurants")
        print("5. Add Menu Item")
        print("6. Update Menu Item")
        print("7. Delete Menu Item")
        print("8. View Menu")
        print("9. Logout")
        choice = input("\nSelect an option: ").strip()

        try:
            current_user = auth.get_current_user()
            if current_user is None:
                print("Please log in first.")
                break

            if choice == "1":
                owner_id = current_user["user_id"]
                name = prompt_text("Restaurant Name: ")
                cuisine = prompt_text("Cuisine: ")
                rating = float(prompt_text("Rating (0-5): "))
                delivery_time = prompt_int("Average Delivery Time: ", minimum=1)
                zone_id = prompt_text("Zone ID: ")
                success, message, _ = catalog.add_restaurant(owner_id, name, cuisine, rating, delivery_time, zone_id)
                print(message if success else f"Error: {message}")
            elif choice == "2":
                restaurant_id = prompt_text("Restaurant ID: ")
                name = input("New Restaurant Name (leave blank to keep current): ").strip() or None
                cuisine = input("New Cuisine (leave blank to keep current): ").strip() or None
                rating_value = input("New Rating (leave blank to keep current): ").strip()
                rating = float(rating_value) if rating_value else None
                delivery_value = input("New Delivery Time (leave blank to keep current): ").strip()
                delivery_time = int(delivery_value) if delivery_value else None
                zone_id = input("New Zone ID (leave blank to keep current): ").strip() or None
                success, message, _ = catalog.update_restaurant(restaurant_id, name=name, cuisine=cuisine, rating=rating, avg_delivery_time=delivery_time, zone_id=zone_id)
                print(message if success else f"Error: {message}")
            elif choice == "3":
                restaurant_id = prompt_text("Restaurant ID: ")
                success, message = catalog.delete_restaurant(restaurant_id)
                print(message if success else f"Error: {message}")
            elif choice == "4":
                restaurants = [restaurant for restaurant in catalog.view_restaurants() if restaurant.get("owner_id") == current_user["user_id"]]
                print_restaurants(restaurants)
            elif choice == "5":
                restaurant_id = prompt_text("Restaurant ID: ")
                item_name = prompt_text("Item Name: ")
                price = float(prompt_text("Price: "))
                veg = input("Vegetarian? (y/n): ").strip().lower() == "y"
                category = prompt_text("Category: ")
                success, message, _ = catalog.add_menu_item(restaurant_id, item_name, price, veg, category)
                print(message if success else f"Error: {message}")
            elif choice == "6":
                restaurant_id = prompt_text("Restaurant ID: ")
                item_id = prompt_text("Item ID: ")
                name = input("New Item Name (leave blank to keep current): ").strip() or None
                price_value = input("New Price (leave blank to keep current): ").strip()
                price = float(price_value) if price_value else None
                veg_input = input("New Vegetarian status (y/n, leave blank to keep current): ").strip().lower()
                veg = True if veg_input == "y" else False if veg_input == "n" else None
                category = input("New Category (leave blank to keep current): ").strip() or None
                success, message, _ = catalog.update_menu_item(restaurant_id, item_id, name=name, price=price, veg=veg, category=category)
                print(message if success else f"Error: {message}")
            elif choice == "7":
                restaurant_id = prompt_text("Restaurant ID: ")
                item_id = prompt_text("Item ID: ")
                success, message = catalog.delete_menu_item(restaurant_id, item_id)
                print(message if success else f"Error: {message}")
            elif choice == "8":
                restaurant_id = prompt_text("Restaurant ID: ")
                print_menu_items(catalog.view_menu(restaurant_id))
            elif choice == "9":
                logout_result = auth.logout()
                print(logout_result[1] if logout_result[0] else f"Error: {logout_result[1]}")
                break
            else:
                print("Invalid choice.")
        except Exception as error:
            print(f"Unexpected error: {error}")


def delivery_dashboard(auth: AuthManager, delivery: DeliveryManager) -> None:
    """Provide the delivery agent experience."""
    while True:
        print_header("DELIVERY AGENT DASHBOARD")
        print("1. View Assigned Deliveries")
        print("2. Mark Order Delivered")
        print("3. My Availability")
        print("4. Logout")
        choice = input("\nSelect an option: ").strip()

        try:
            current_user = auth.get_current_user()
            if current_user is None:
                print("Please log in first.")
                break
            if choice == "1":
                print("Assigned deliveries are managed by the delivery module.")
            elif choice == "2":
                agent_id = current_user["user_id"]
                success = delivery.mark_delivered(agent_id)
                print("Completed" if success else "Failed")
            elif choice == "3":
                agent_info = delivery.list_all_agents().get(current_user["user_id"])
                if agent_info is None:
                    print("Agent not found.")
                else:
                    status = "Available" if agent_info.get("is_available") else "Busy"
                    print(f"{status}")
            elif choice == "4":
                logout_result = auth.logout()
                print(logout_result[1] if logout_result[0] else f"Error: {logout_result[1]}")
                break
            else:
                print("Invalid choice.")
        except Exception as error:
            print(f"Unexpected error: {error}")


def admin_dashboard(auth: AuthManager, catalog: RestaurantManager, orders: OrderManager, delivery: DeliveryManager) -> None:
    """Provide the admin experience."""
    while True:
        print_header("ADMIN DASHBOARD")
        print("1. View Users")
        print("2. View Restaurants")
        print("3. View Orders")
        print("4. Top Rated Delivery Agents")
        print("5. Logout")
        choice = input("\nSelect an option: ").strip()

        try:
            if choice == "1":
                print_users(auth.list_users())
            elif choice == "2":
                print_restaurants(catalog.view_restaurants())
            elif choice == "3":
                print_orders(orders.get_all_orders())
            elif choice == "4":
                for agent_id, info in delivery.top_rated_agents(5):
                    print(f"{agent_id} | {info['name']} | Rating: {info['rating']}")
            elif choice == "5":
                logout_result = auth.logout()
                print(logout_result[1] if logout_result[0] else f"Error: {logout_result[1]}")
                break
            else:
                print("Invalid choice.")
        except Exception as error:
            print(f"Unexpected error: {error}")


def track_order_flow(orders: OrderManager) -> None:
    """Allow a customer to see the current order status history."""
    order_id = prompt_text("Order ID: ")
    order = orders.get_order(order_id)
    if order is None:
        print("Order not found.")
        return
    history = orders.get_order_history(order_id)
    print("\nOrder History:")
    for entry in history:
        print(f"{entry['time']} | {entry['status']}")


def main() -> None:
    """Run the integrated FoodExpress console application."""
    auth = AuthManager()
    catalog = RestaurantManager()
    orders = OrderManager(
        menu_items={},
        combo_offers={},
        valid_restaurant_ids={restaurant["restaurant_id"] for restaurant in catalog.view_restaurants()},
        file_path=os.path.join(BASE_DIR, "orders", "orders.json"),
    )
    delivery = DeliveryManager(
        agents_path=os.path.join(BASE_DIR, "delivery", "agents.json"),
        graph_path=os.path.join(BASE_DIR, "delivery", "zones_graph.json"),
    )
    start(auth, catalog, orders, delivery)


if __name__ == "__main__":
    main()