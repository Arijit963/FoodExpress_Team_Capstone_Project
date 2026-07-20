import hashlib
import json
import os

USER_FILE = "users.json"


class AuthManager:

    def __init__(self):
        self.users = {}
        self.load_users()

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def load_users(self):

        if os.path.exists(USER_FILE):
            with open(USER_FILE, "r") as file:
                self.users = json.load(file)
        else:
            self.users = {}

    def save_users(self):

        with open(USER_FILE, "w") as file:
            json.dump(self.users, file, indent=4)

    def register(self, name, email, password, role):

        if email in self.users:
            print("Email already exists!")
            return

        user_id = "U" + str(len(self.users) + 1001)

        password_hash = self.hash_password(password)

        self.users[email] = {

            "user_id": user_id,
            "name": name,
            "email": email,
            "password_hash": password_hash,
            "role": role
        }

        self.save_users()

        print("Registration Successful!")
        print("User ID:", user_id)

    def login(self, email, password):

        if email not in self.users:
            print("User not found")
            return None

        password_hash = self.hash_password(password)

        if self.users[email]["password_hash"] == password_hash:

            print("Login Successful")

            session = {

                "user_id": self.users[email]["user_id"],
                "name": self.users[email]["name"],
                "role": self.users[email]["role"]
            }

            return session

        else:
            print("Wrong Password")
            return None