from collections import deque
from datetime import datetime


# MENU DATA
menu = {
    1: ("Burger", 120),
    2: ("Pizza", 250),
    3: ("Fries", 80),
    4: ("Coke", 50),
    5: ("Sandwich", 150)
}

# Combo offers -> {code: (combo_name, [item codes included])}
# Combo codes start at 101 so they never clash with menu codes (1-5)
combos = {
    101: ("Burger + Coke Combo", [1, 4]),
    102: ("Fries + Coke Combo", [3, 4]),
    103: ("Sandwich + Coke Combo", [5, 4]),
    104: ("Pizza + Coke Combo", [2, 4]),
}

COMBO_DISCOUNT = 0.05   # 5% discount on every combo


def combo_original_price(item_codes):
    """Sum of individual prices for the items inside a combo."""
    return sum(menu[code][1] for code in item_codes)


def combo_final_price(item_codes):
    """Price after applying the 5% combo discount."""
    original = combo_original_price(item_codes)
    return round(original * (1 - COMBO_DISCOUNT), 2)

# LINKED LIST (STATUS)
class OrderStatusNode:
    def __init__(self, status, date, time):
        self.status = status
        self.date = date
        self.time = time
        self.next = None
#   ORDER CLASS

class Order:
    def __init__(self, order_id, customer_id, restaurant_id, cart):
        self.order_id = order_id
        self.customer_id = customer_id
        self.restaurant_id = restaurant_id
        self.cart = cart          # list of cart entry dicts
        self.status_head = None

    def add_status(self, status):
        now = datetime.now()
        current_date = now.strftime("%d-%m-%Y")
        current_time = now.strftime("%I:%M:%S %p")
        node = OrderStatusNode(status, current_date, current_time)

        if self.status_head is None:
            self.status_head = node
        else:
            temp = self.status_head
            while temp.next:
                temp = temp.next
            temp.next = node

    def show_status(self):
        print("\n========== ORDER STATUS HISTORY ==========")

        # Collect all nodes first so we can size the columns evenly
        statuses = []
        dates = []
        times = []
        temp = self.status_head
        while temp:
            statuses.append(temp.status)
            dates.append(temp.date)
            times.append(temp.time)
            temp = temp.next

        if not statuses:
            print("No status updates yet.")
            return

        
        col_widths = [
            max(len(statuses[i]), len(dates[i]), len(times[i]))
            for i in range(len(statuses))
        ]
        separator = "  ->  "

        status_row = separator.join(statuses[i].ljust(col_widths[i]) for i in range(len(statuses)))
        date_row = separator.join(dates[i].ljust(col_widths[i]) for i in range(len(dates)))
        time_row = separator.join(times[i].ljust(col_widths[i]) for i in range(len(times)))

        print(status_row)
        print(date_row)
        print(time_row)



#    CART (STACK) HELPERS
cart = []   # acts as a stack -> we only ever push/pop from the end

def add_single_item(code):
    name, price = menu[code]
    cart.append({
        "name": name,
        "is_combo": False,
        "original": price,
        "final": price
    })
    print(f"{name} added to cart.")


def add_combo(code):
    combo_name, item_codes = combos[code]
    original = combo_original_price(item_codes)
    final = combo_final_price(item_codes)
    cart.append({
        "name": combo_name,
        "is_combo": True,
        "original": original,
        "final": final
    })
    print(f"{combo_name} added to cart. (You save Rs.{round(original - final, 2)})")


def print_cart(cart_list, title):
    print(f"\n========== {title} ==========")

    if len(cart_list) == 0:
        print("Cart is Empty")
        return 0, 0

    total_original = 0
    total_final = 0

    for entry in cart_list:
        tag = " [COMBO]" if entry["is_combo"] else ""
        if entry["is_combo"]:
            print(f"{entry['name']}{tag} - Rs.{entry['original']} "
                  f"-> Rs.{entry['final']} (5% off)")
        else:
            print(f"{entry['name']} - Rs.{entry['final']}")

        total_original += entry["original"]
        total_final += entry["final"]

    return total_original, total_final



# MAIN PROGRAM
print("====================================")
print("      WELCOME TO FOOD EXPRESS")
print("====================================")

# MENU (shown once) 
print("\n----------- INDIVIDUAL ITEMS -----------")
for key, value in menu.items():
    print(f"{key}. {value[0]} - Rs.{value[1]}")

print("\n----------- COMBO OFFERS (5% OFF) -----------")
for key, (combo_name, item_codes) in combos.items():
    original = combo_original_price(item_codes)
    final = combo_final_price(item_codes)
    print(f"{key}. {combo_name} - Rs.{original} -> Rs.{final}")

print("\nEnter 0 to Checkout")

#  TAKE ORDER 
while True:
    choice = int(input("\nEnter Item/Combo Number: "))

    if choice == 0:
        break

    elif choice in menu:
        add_single_item(choice)

    elif choice in combos:
        add_combo(choice)

    else:
        print("Invalid Item/Combo Number!")

#  VIEW CART 
orig_total, final_total = print_cart(cart, "YOUR CART")
print(f"\nOriginal Total = Rs.{orig_total}")
print(f"Discount        = Rs.{round(orig_total - final_total, 2)}")
print(f"Payable Total   = Rs.{final_total}")

# UNDO (STACK POP)
if len(cart) > 0:
    undo = input("\nDo you want to Remove Last Item? (yes/no): ")

    if undo.lower() == "yes":
        removed = cart.pop()
        print(f"{removed['name']} removed successfully.")

# FINAL CART 
orig_total, final_total = print_cart(cart, "FINAL CART")
print(f"\nOriginal Total = Rs.{orig_total}")
print(f"Discount        = Rs.{round(orig_total - final_total, 2)}")
print(f"Final Bill      = Rs.{final_total}")

# PLACE ORDER 
if len(cart) > 0:

    place = input("\nPlace Order? (yes/no): ")

    if place.lower() == "yes":

        kitchen_queue = deque()

        order = Order("OD2031", "C101", "R101", cart)

        order.add_status("Placed")
        kitchen_queue.append(order)

        print("\nOrder Placed Successfully!")

        input("\nPress Enter to Start Preparing...")
        kitchen_queue[0].add_status("Preparing")

        input("Press Enter when Out for Delivery...")
        kitchen_queue[0].add_status("Out for Delivery")

        input("Press Enter after Delivery...")
        kitchen_queue[0].add_status("Delivered")

        current_order = kitchen_queue.popleft()

        current_order.show_status()

        print("\nThank You for Ordering from Food Express!")

    else:
        print("Order Cancelled!")

else:
    print("\nNo items in cart. Order cannot be placed.")
