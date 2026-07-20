import json
import os
import re
from typing import Any, Callable, Dict, List, Optional, Tuple


class RestaurantManager:
    """Manage restaurants and menu items for FoodExpress."""

    def __init__(self) -> None:
        self.file_path = os.path.join(
            os.path.dirname(__file__),
            "restaurants.json"
        )
        self.restaurants = self.load_data()

    def load_data(self) -> Dict[str, Dict[str, Any]]:
        """Load restaurant data from JSON.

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

        sanitized: Dict[str, Dict[str, Any]] = {}
        for restaurant_id, restaurant_data in data.items():
            if not isinstance(restaurant_id, str) or not isinstance(restaurant_data, dict):
                continue

            menu = restaurant_data.get("menu", [])
            if not isinstance(menu, list):
                menu = []

            sanitized[restaurant_id] = {
                "restaurant_id": restaurant_data.get("restaurant_id", restaurant_id),
                "owner_id": restaurant_data.get("owner_id", ""),
                "name": restaurant_data.get("name", ""),
                "cuisine": restaurant_data.get("cuisine", ""),
                "rating": float(restaurant_data.get("rating", 0.0))
                if isinstance(restaurant_data.get("rating"), (int, float))
                else 0.0,
                "avg_delivery_time": int(restaurant_data.get("avg_delivery_time", 0))
                if isinstance(restaurant_data.get("avg_delivery_time"), (int, float))
                else 0,
                "zone_id": restaurant_data.get("zone_id", ""),
                "menu": menu,
            }

        return sanitized

    def save_data(self) -> None:
        """Save restaurant data to JSON.

        Time Complexity: O(n)
        Space Complexity: O(n)
        """
        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(self.restaurants, file, indent=4)
            file.write("\n")

    def generate_restaurant_id(self) -> str:
        """Generate the next restaurant ID.

        Time Complexity: O(n)
        Space Complexity: O(n)
        """
        if not self.restaurants:
            return "R001"

        numbers = []
        for restaurant_id in self.restaurants.keys():
            if isinstance(restaurant_id, str) and self._is_valid_restaurant_id(restaurant_id):
                numbers.append(int(restaurant_id[1:]))

        if not numbers:
            return "R001"

        return f"R{max(numbers) + 1:03}"

    def generate_menu_item_id(self, restaurant: Dict[str, Any]) -> str:
        """Generate the next menu item ID for a restaurant.

        Time Complexity: O(m)
        Space Complexity: O(1)
        """
        if not restaurant.get("menu"):
            return "M001"

        numbers = []
        for item in restaurant.get("menu", []):
            item_id = item.get("item_id", "")
            if isinstance(item_id, str) and self._is_valid_menu_item_id(item_id):
                numbers.append(int(item_id[1:]))

        if not numbers:
            return "M001"

        return f"M{max(numbers) + 1:03}"

    def view_restaurants(self) -> List[Dict[str, Any]]:
        """Return all restaurants.

        Time Complexity: O(n)
        Space Complexity: O(n)
        """
        return list(self.restaurants.values())

    def add_restaurant(
        self,
        owner_id: str,
        name: str,
        cuisine: str,
        rating: float,
        avg_delivery_time: int,
        zone_id: str,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Add a new restaurant after validating inputs.

        Time Complexity: O(n)
        Space Complexity: O(1)
        """
        if not owner_id.strip():
            return False, "Owner ID is required.", None
        if not name.strip():
            return False, "Restaurant name is required.", None
        if not cuisine.strip():
            return False, "Cuisine is required.", None
        if not zone_id.strip():
            return False, "Zone ID is required.", None
        if not self._is_valid_rating(rating):
            return False, "Rating must be between 0 and 5.", None
        if not self._is_valid_delivery_time(avg_delivery_time):
            return False, "Delivery time must be a positive integer.", None
        if self._restaurant_name_exists(name):
            return False, "A restaurant with this name already exists.", None

        restaurant_id = self.generate_restaurant_id()
        restaurant = {
            "restaurant_id": restaurant_id,
            "owner_id": owner_id.strip(),
            "name": name.strip(),
            "cuisine": cuisine.strip(),
            "rating": round(float(rating), 1),
            "avg_delivery_time": int(avg_delivery_time),
            "zone_id": zone_id.strip(),
            "menu": [],
        }
        self.restaurants[restaurant_id] = restaurant
        self.save_data()
        return True, f"Restaurant '{name.strip()}' added successfully.", restaurant

    def update_restaurant(
        self,
        restaurant_id: str,
        owner_id: Optional[str] = None,
        name: Optional[str] = None,
        cuisine: Optional[str] = None,
        rating: Optional[float] = None,
        avg_delivery_time: Optional[int] = None,
        zone_id: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Update an existing restaurant.

        Time Complexity: O(n)
        Space Complexity: O(1)
        """
        restaurant = self.get_restaurant_by_id(restaurant_id)
        if restaurant is None:
            return False, "Restaurant not found.", None

        if name is not None:
            if not name.strip():
                return False, "Restaurant name cannot be empty.", None
            if name.strip().casefold() != restaurant["name"].casefold() and self._restaurant_name_exists(name, restaurant_id):
                return False, "A restaurant with this name already exists.", None
            restaurant["name"] = name.strip()

        if cuisine is not None:
            if not cuisine.strip():
                return False, "Cuisine cannot be empty.", None
            restaurant["cuisine"] = cuisine.strip()

        if owner_id is not None:
            if not owner_id.strip():
                return False, "Owner ID cannot be empty.", None
            restaurant["owner_id"] = owner_id.strip()

        if zone_id is not None:
            if not zone_id.strip():
                return False, "Zone ID cannot be empty.", None
            restaurant["zone_id"] = zone_id.strip()

        if rating is not None:
            if not self._is_valid_rating(rating):
                return False, "Rating must be between 0 and 5.", None
            restaurant["rating"] = round(float(rating), 1)

        if avg_delivery_time is not None:
            if not self._is_valid_delivery_time(avg_delivery_time):
                return False, "Delivery time must be a positive integer.", None
            restaurant["avg_delivery_time"] = int(avg_delivery_time)

        self.save_data()
        return True, "Restaurant updated successfully.", restaurant

    def delete_restaurant(self, restaurant_id: str) -> Tuple[bool, str]:
        """Delete a restaurant.

        Time Complexity: O(1)
        Space Complexity: O(1)
        """
        if not self._is_valid_restaurant_id(restaurant_id):
            return False, "Invalid restaurant ID."

        if self.get_restaurant_by_id(restaurant_id) is None:
            return False, "Restaurant not found."

        del self.restaurants[restaurant_id]
        self.save_data()
        return True, f"{restaurant_id} deleted successfully."

    def search_restaurant(self, keyword: str) -> List[Dict[str, Any]]:
        """Search restaurants by name or cuisine.

        Time Complexity: O(n)
        Space Complexity: O(k)
        """
        query = keyword.strip().lower()
        if not query:
            return []

        results = []
        for restaurant in self.restaurants.values():
            name = str(restaurant.get("name", "")).lower()
            cuisine = str(restaurant.get("cuisine", "")).lower()
            if query in name or query in cuisine:
                results.append(restaurant)

        return results

    def get_restaurant_by_id(self, restaurant_id: str) -> Optional[Dict[str, Any]]:
        """Return a restaurant by ID if it exists."""
        if not self._is_valid_restaurant_id(restaurant_id):
            return None
        return self.restaurants.get(restaurant_id)

    def add_menu_item(
        self,
        restaurant_id: str,
        name: str,
        price: float,
        veg: bool,
        category: str,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Add a menu item to a restaurant.

        Time Complexity: O(m)
        Space Complexity: O(1)
        """
        restaurant = self.get_restaurant_by_id(restaurant_id)
        if restaurant is None:
            return False, "Restaurant not found.", None
        if not self._is_valid_restaurant_id(restaurant_id):
            return False, "Invalid restaurant ID.", None
        if not name.strip():
            return False, "Item name is required.", None
        if not category.strip():
            return False, "Category is required.", None
        if not self._is_valid_price(price):
            return False, "Price must be a positive number.", None

        item_id = self.generate_menu_item_id(restaurant)
        item = {
            "item_id": item_id,
            "name": name.strip(),
            "price": round(float(price), 2),
            "veg": bool(veg),
            "category": category.strip(),
        }
        restaurant.setdefault("menu", []).append(item)
        self.save_data()
        return True, f"Menu item '{name.strip()}' added successfully.", item

    def view_menu(self, restaurant_id: str) -> List[Dict[str, Any]]:
        """Return the menu for a restaurant.

        Time Complexity: O(m)
        Space Complexity: O(m)
        """
        restaurant = self.get_restaurant_by_id(restaurant_id)
        if restaurant is None:
            return []
        return list(restaurant.get("menu", []))

    def update_menu_item(
        self,
        restaurant_id: str,
        item_id: str,
        name: Optional[str] = None,
        price: Optional[float] = None,
        veg: Optional[bool] = None,
        category: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Update an existing menu item.

        Time Complexity: O(m)
        Space Complexity: O(1)
        """
        restaurant = self.get_restaurant_by_id(restaurant_id)
        if restaurant is None:
            return False, "Restaurant not found.", None

        if not self._is_valid_menu_item_id(item_id):
            return False, "Invalid menu item ID.", None

        item = self._find_menu_item(restaurant, item_id)
        if item is None:
            return False, "Menu item not found.", None

        if name is not None:
            if not name.strip():
                return False, "Item name cannot be empty.", None
            item["name"] = name.strip()

        if price is not None:
            if not self._is_valid_price(price):
                return False, "Price must be a positive number.", None
            item["price"] = round(float(price), 2)

        if veg is not None:
            item["veg"] = bool(veg)

        if category is not None:
            if not category.strip():
                return False, "Category cannot be empty.", None
            item["category"] = category.strip()

        self.save_data()
        return True, "Menu item updated successfully.", item

    def delete_menu_item(self, restaurant_id: str, item_id: str) -> Tuple[bool, str]:
        """Delete a menu item from a restaurant.

        Time Complexity: O(m)
        Space Complexity: O(1)
        """
        restaurant = self.get_restaurant_by_id(restaurant_id)
        if restaurant is None:
            return False, "Restaurant not found."

        if not self._is_valid_menu_item_id(item_id):
            return False, "Invalid menu item ID."

        menu = restaurant.get("menu", [])
        item = self._find_menu_item(restaurant, item_id)
        if item is None:
            return False, "Menu item not found."

        menu.remove(item)
        self.save_data()
        return True, f"Menu item {item_id} deleted successfully."

    def filter_menu(
        self,
        restaurant_id: str,
        max_price: Optional[float] = None,
        veg_only: bool = False,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Filter menu items by price, vegetarian status, and category.

        Time Complexity: O(m)
        Space Complexity: O(k)
        """
        restaurant = self.get_restaurant_by_id(restaurant_id)
        if restaurant is None:
            return []

        items = []
        for item in restaurant.get("menu", []):
            if max_price is not None and item.get("price", 0) > max_price:
                continue
            if veg_only and not item.get("veg", False):
                continue
            if category is not None and category.strip().casefold() not in str(item.get("category", "")).casefold():
                continue
            items.append(item)

        return items

    def sort_restaurants_by_rating(self) -> List[Dict[str, Any]]:
        """Sort restaurants by rating.

        Time Complexity: O(n log n)
        Space Complexity: O(n)
        """
        restaurants = list(self.restaurants.values())
        return self._merge_sort(restaurants, lambda restaurant: float(restaurant.get("rating", 0)))

    def sort_restaurants_by_delivery_time(self) -> List[Dict[str, Any]]:
        """Sort restaurants by average delivery time.

        Time Complexity: O(n log n)
        Space Complexity: O(n)
        """
        restaurants = list(self.restaurants.values())
        return self._merge_sort(restaurants, lambda restaurant: int(restaurant.get("avg_delivery_time", 0)))

    def sort_restaurants_alphabetically(self) -> List[Dict[str, Any]]:
        """Sort restaurants by name.

        Time Complexity: O(n log n)
        Space Complexity: O(n)
        """
        restaurants = list(self.restaurants.values())
        return self._merge_sort(restaurants, lambda restaurant: str(restaurant.get("name", "")).casefold())

    def _merge_sort(
        self,
        items: List[Dict[str, Any]],
        key_fn: Callable[[Dict[str, Any]], Any],
    ) -> List[Dict[str, Any]]:
        """Perform manual merge sort without using built-in sort methods."""
        if len(items) <= 1:
            return items

        middle = len(items) // 2
        left = self._merge_sort(items[:middle], key_fn)
        right = self._merge_sort(items[middle:], key_fn)
        return self._merge(left, right, key_fn)

    def _merge(
        self,
        left: List[Dict[str, Any]],
        right: List[Dict[str, Any]],
        key_fn: Callable[[Dict[str, Any]], Any],
    ) -> List[Dict[str, Any]]:
        """Merge two sorted lists."""
        merged: List[Dict[str, Any]] = []
        left_index = 0
        right_index = 0

        while left_index < len(left) and right_index < len(right):
            if key_fn(left[left_index]) <= key_fn(right[right_index]):
                merged.append(left[left_index])
                left_index += 1
            else:
                merged.append(right[right_index])
                right_index += 1

        while left_index < len(left):
            merged.append(left[left_index])
            left_index += 1

        while right_index < len(right):
            merged.append(right[right_index])
            right_index += 1

        return merged

    def _find_menu_item(self, restaurant: Dict[str, Any], item_id: str) -> Optional[Dict[str, Any]]:
        """Find a menu item by ID."""
        for item in restaurant.get("menu", []):
            if item.get("item_id") == item_id:
                return item
        return None

    def _is_valid_restaurant_id(self, restaurant_id: str) -> bool:
        return bool(re.fullmatch(r"R\d{3}", restaurant_id))

    def _is_valid_menu_item_id(self, item_id: str) -> bool:
        return bool(re.fullmatch(r"M\d{3}", item_id))

    def _is_valid_rating(self, rating: float) -> bool:
        try:
            value = float(rating)
        except (TypeError, ValueError):
            return False
        return 0.0 <= value <= 5.0

    def _is_valid_price(self, price: float) -> bool:
        try:
            value = float(price)
        except (TypeError, ValueError):
            return False
        return value > 0

    def _is_valid_delivery_time(self, delivery_time: int) -> bool:
        try:
            value = int(delivery_time)
        except (TypeError, ValueError):
            return False
        return value > 0

    def _restaurant_name_exists(self, name: str, current_id: Optional[str] = None) -> bool:
        """Check whether a restaurant name already exists."""
        target = name.strip().casefold()
        for restaurant_id, restaurant in self.restaurants.items():
            if restaurant_id == current_id:
                continue
            if str(restaurant.get("name", "")).strip().casefold() == target:
                return True
        return False
        