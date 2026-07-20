from catalog.restaurant_manager import RestaurantManager

manager = RestaurantManager()

manager.add_restaurant(
    owner_id="U002",
    name="Spice Route",
    cuisine="Indian",
    rating=4.7,
    avg_delivery_time=25,
    zone_id="Z3"
)

manager.view_restaurants()

results = manager.search_restaurant("Indian")

print("\nSearch Results:")

for restaurant in results:
    print(restaurant["name"])