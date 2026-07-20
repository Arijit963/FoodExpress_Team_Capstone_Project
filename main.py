from auth.auth_manager import AuthManager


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


def print_users(users: list[dict]) -> None:
    """Show users in a simple table."""
    if not users:
        print("No users found.")
        return

    print("\n=== USERS ===")
    for user in users:
        print(
            f"{user['user_id']} | {user['name']} | {user['email']} | {user['role']}"
        )


def main() -> None:
    """Run the authentication CLI."""
    manager = AuthManager()

    while True:
        print("\n===========================")
        print("FOOD EXPRESS AUTH MODULE")
        print("===========================")
        print("1 Register Customer")
        print("2 Register Restaurant Owner")
        print("3 Register Delivery Agent")
        print("4 Login")
        print("5 Logout")
        print("6 Current Session")
        print("7 List Users")
        print("8 Search User")
        print("9 Delete User")
        print("10 Exit")

        choice = input("\nSelect an option: ").strip()

        try:
            if choice == "1":
                name = prompt_text("Name: ")
                email = prompt_text("Email: ")
                password = prompt_password("Password: ")
                success, message, _ = manager.register_user(name, email, password, "customer")
                print(message if success else f"Error: {message}")

            elif choice == "2":
                name = prompt_text("Name: ")
                email = prompt_text("Email: ")
                password = prompt_password("Password: ")
                success, message, _ = manager.register_user(name, email, password, "owner")
                print(message if success else f"Error: {message}")

            elif choice == "3":
                name = prompt_text("Name: ")
                email = prompt_text("Email: ")
                password = prompt_password("Password: ")
                zone_id = prompt_text("Zone ID: ")
                success, message, _ = manager.register_user(
                    name,
                    email,
                    password,
                    "agent",
                    zone_id=zone_id,
                )
                print(message if success else f"Error: {message}")

            elif choice == "4":
                email = prompt_text("Email: ")
                password = prompt_password("Password: ")
                success, message, user = manager.login(email, password)
                print(message if success else f"Error: {message}")
                if user is not None:
                    print(f"Role: {user['role']}")

            elif choice == "5":
                success, message = manager.logout()
                print(message if success else f"Error: {message}")

            elif choice == "6":
                current_user = manager.get_current_user()
                if current_user is None:
                    print("No active session.")
                else:
                    print(f"Logged in as {current_user['name']} ({current_user['role']})")

            elif choice == "7":
                print_users(manager.list_users())

            elif choice == "8":
                keyword = prompt_text("Search term: ")
                print_users(manager.search_users(keyword))

            elif choice == "9":
                user_id = prompt_text("User ID: ")
                success, message = manager.delete_user(user_id)
                print(message if success else f"Error: {message}")

            elif choice == "10":
                print("Exiting...")
                break

            else:
                print("Invalid choice. Please try again.")

        except Exception as error:
            print(f"Unexpected error: {error}")


if __name__ == "__main__":
    main()