import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple


class AuthManager:
    """Handle authentication and user management for FoodExpress."""

    def __init__(self) -> None:
        self.file_path = os.path.join(
            os.path.dirname(__file__),
            "users.json"
        )
        self.users: Dict[str, Dict[str, Any]] = self.load_data()
        self.current_user_id: Optional[str] = None

    def load_data(self) -> Dict[str, Dict[str, Any]]:
        """Load users from JSON.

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
        for user_id, user_data in data.items():
            if not isinstance(user_id, str) or not isinstance(user_data, dict):
                continue
            role = str(user_data.get("role", "customer")).strip().lower()
            user = {
                "user_id": str(user_data.get("user_id", user_id)),
                "name": str(user_data.get("name", "")),
                "email": str(user_data.get("email", "")),
                "password_hash": str(user_data.get("password_hash", "")),
                "role": role,
            }
            if role == "agent":
                user["zone_id"] = str(user_data.get("zone_id", ""))
                user["is_available"] = bool(user_data.get("is_available", True))
                user["rating"] = float(user_data.get("rating", 0.0))
            sanitized[user_id] = user

        return sanitized

    def save_data(self) -> None:
        """Persist users to JSON.

        Time Complexity: O(n)
        Space Complexity: O(n)
        """
        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(self.users, file, indent=4)
            file.write("\n")

    def generate_user_id(self, role: str) -> str:
        """Generate a unique user ID based on the role.

        Time Complexity: O(n)
        Space Complexity: O(1)
        """
        normalized_role = role.strip().lower()
        if normalized_role == "admin":
            prefix = "AD"
        elif normalized_role in {"agent"}:
            prefix = "A"
        else:
            prefix = "U"

        numbers: List[int] = []
        for user_id in self.users.keys():
            if isinstance(user_id, str) and user_id.startswith(prefix):
                numeric_part = user_id[len(prefix):]
                if numeric_part.isdigit():
                    numbers.append(int(numeric_part))

        next_number = max(numbers) + 1 if numbers else 1
        return f"{prefix}{next_number:03d}"

    def hash_password(self, password: str) -> str:
        """Hash a clear-text password with SHA-256."""
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against a stored hash."""
        return self.hash_password(password) == password_hash

    def validate_email(self, email: str) -> bool:
        """Validate the email format."""
        pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
        return bool(re.fullmatch(pattern, email.strip()))

    def validate_password(self, password: str) -> bool:
        """Validate the password strength."""
        if len(password) < 8:
            return False
        if not re.search(r"[A-Z]", password):
            return False
        if not re.search(r"[a-z]", password):
            return False
        if not re.search(r"\d", password):
            return False
        return True

    def register_user(
        self,
        name: str,
        email: str,
        password: str,
        role: str,
        zone_id: Optional[str] = None,
        is_available: bool = True,
        rating: Optional[float] = None,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Register a new user after validation."""
        if not name.strip():
            return False, "Name is required.", None
        if not self.validate_email(email):
            return False, "Invalid email format.", None
        if not self.validate_password(password):
            return False, "Weak password. Use at least 8 chars, including uppercase, lowercase, and a number.", None
        normalized_role = role.strip().lower()
        if normalized_role not in {"customer", "owner", "agent", "admin"}:
            return False, "Invalid role.", None
        if self.get_user_by_email(email) is not None:
            return False, "Duplicate email detected.", None

        if normalized_role == "agent":
            if not zone_id or not str(zone_id).strip():
                return False, "Zone ID is required for agents.", None
            if rating is None:
                rating = 5.0

        user_id = self.generate_user_id(normalized_role)
        user: Dict[str, Any] = {
            "user_id": user_id,
            "name": name.strip(),
            "email": email.strip().lower(),
            "password_hash": self.hash_password(password),
            "role": normalized_role,
        }
        if normalized_role == "agent":
            user["zone_id"] = str(zone_id).strip()
            user["is_available"] = bool(is_available)
            user["rating"] = round(float(rating), 1)

        self.users[user_id] = user
        self.save_data()
        return True, f"User '{name.strip()}' registered successfully.", user

    def login(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Authenticate a user and start a session."""
        user = self.get_user_by_email(email)
        if user is None:
            return False, "User not found.", None
        if not self.verify_password(password, str(user.get("password_hash", ""))):
            return False, "Wrong password.", None

        self.current_user_id = user["user_id"]
        return True, f"Welcome, {user['name']}.", user

    def logout(self) -> Tuple[bool, str]:
        """End the current session."""
        if self.current_user_id is None:
            return False, "No active session."
        self.current_user_id = None
        return True, "Logged out successfully."

    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Return the currently logged-in user."""
        if self.current_user_id is None:
            return None
        return self.get_user_by_id(self.current_user_id)

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Return a user by ID if it exists."""
        return self.users.get(user_id)

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Return a user by email if it exists."""
        target_email = email.strip().lower()
        for user in self.users.values():
            if str(user.get("email", "")).lower() == target_email:
                return user
        return None

    def delete_user(self, user_id: str) -> Tuple[bool, str]:
        """Delete a user account, but never the current session user."""
        if not user_id.strip():
            return False, "User ID is required."
        if self.current_user_id == user_id:
            return False, "Cannot delete the logged-in user."
        if self.get_user_by_id(user_id) is None:
            return False, "User not found."

        del self.users[user_id]
        self.save_data()
        return True, f"User {user_id} deleted successfully."

    def update_user(
        self,
        user_id: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        password: Optional[str] = None,
        role: Optional[str] = None,
        zone_id: Optional[str] = None,
        is_available: Optional[bool] = None,
        rating: Optional[float] = None,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Update an existing user."""
        user = self.get_user_by_id(user_id)
        if user is None:
            return False, "User not found.", None

        if name is not None:
            if not name.strip():
                return False, "Name cannot be empty.", None
            user["name"] = name.strip()

        if email is not None:
            if not self.validate_email(email):
                return False, "Invalid email format.", None
            normalized_email = email.strip().lower()
            if normalized_email != str(user.get("email", "")).lower() and self.get_user_by_email(normalized_email) is not None:
                return False, "Duplicate email detected.", None
            user["email"] = normalized_email

        if password is not None:
            if not self.validate_password(password):
                return False, "Weak password. Use at least 8 chars, including uppercase, lowercase, and a number.", None
            user["password_hash"] = self.hash_password(password)

        if role is not None:
            normalized_role = role.strip().lower()
            if normalized_role not in {"customer", "owner", "agent", "admin"}:
                return False, "Invalid role.", None
            user["role"] = normalized_role

        if zone_id is not None:
            user["zone_id"] = str(zone_id).strip()

        if is_available is not None:
            user["is_available"] = bool(is_available)

        if rating is not None:
            user["rating"] = round(float(rating), 1)

        self.save_data()
        return True, "User updated successfully.", user

    def list_users(self) -> List[Dict[str, Any]]:
        """Return all users."""
        return list(self.users.values())

    def search_users(self, keyword: str) -> List[Dict[str, Any]]:
        """Search users by name, email, or role."""
        query = keyword.strip().lower()
        if not query:
            return []

        results: List[Dict[str, Any]] = []
        for user in self.users.values():
            if query in str(user.get("name", "")).lower():
                results.append(user)
            elif query in str(user.get("email", "")).lower():
                results.append(user)
            elif query in str(user.get("role", "")).lower():
                results.append(user)
        return results
