class User:
    def __init__(self, user_id, name, email, password_hash, role):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.role = role


class Customer(User):
    pass


class RestaurantOwner(User):
    pass


class DeliveryAgent(User):
    def __init__(self, user_id, name, email, password_hash, role,
                 zone_id="", is_available=True):

        super().__init__(user_id, name, email, password_hash, role)

        self.zone_id = zone_id
        self.is_available = is_available