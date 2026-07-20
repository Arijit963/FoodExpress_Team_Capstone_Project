from auth_manager import AuthManager

auth = AuthManager()

while True:

    print("\n===== FoodExpress =====")
    print("1.Register")
    print("2.Login")
    print("3.Exit")

    choice = input("Enter Choice: ")

    if choice == "1":

        name = input("Name : ")
        email = input("Email : ")
        password = input("Password : ")
        role = input("Role(customer/owner/agent): ")

        auth.register(name, email, password, role)

    elif choice == "2":

        email = input("Email : ")
        password = input("Password : ")

        session = auth.login(email, password)

        if session:

            print("\nWelcome", session["name"])
            print("Role :", session["role"])

            if session["role"] == "customer":
                print("Customer Menu")

            elif session["role"] == "owner":
                print("Restaurant Owner Menu")

            elif session["role"] == "agent":
                print("Delivery Agent Menu")

    elif choice == "3":
        break

    else:
        print("Invalid Choice")