# ===============================
# Flask based Simple E-Commerce App
# ===============================

from flask import Flask, render_template, redirect, url_for, session, request
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = "mysecret"   # session data ke liye secret key

# 🟢 Product data load karna (data.csv se)
data = pd.read_csv("data.csv")

# ------------------------------
# Home page (Products show karna)
# ------------------------------
@app.route("/")
def index():
    products = data.to_dict(orient="records")   # dataframe ko dict me convert kiya
    return render_template("index.html", items=products)


# ------------------------------
# Add to Cart
# ------------------------------
@app.route("/add_to_cart/<int:item_id>")
def add_to_cart(item_id):
    # id ke hisaab se product nikalna
    item = data[data["id"] == item_id].to_dict(orient="records")[0]
    item["quantity"] = 1   # default quantity = 1

    # agar cart pehli baar ban raha hai
    if "cart" not in session:
        session["cart"] = []

    session["cart"].append(item)
    session.modified = True
    return redirect(url_for("cart"))


# ------------------------------
# Cart Page
# ------------------------------
@app.route("/cart")
def cart():
    cart = session.get("cart", [])
    total = sum([item["price"] * item["quantity"] for item in cart]) if cart else 0
    return render_template("cart.html", cart=cart, total=total)


# ------------------------------
# Quantity Update (+ / - button se)
# ------------------------------
@app.route('/update_quantity/<int:item_id>', methods=['POST'])
def update_quantity(item_id):
    action = request.form.get("action")   # button ka action (increase/decrease)
    cart = session.get('cart', [])

    for item in cart:
        if item['id'] == item_id:  
            if action == "increase":
                item['quantity'] += 1
            elif action == "decrease" and item['quantity'] > 1:
                item['quantity'] -= 1
            break  

    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart'))


# ------------------------------
# Remove Item from Cart
# ------------------------------
@app.route("/remove_from_cart/<int:item_id>")
def remove_from_cart(item_id):
    if "cart" in session:
        cart = session["cart"]
        for i, item in enumerate(cart):
            if item["id"] == item_id:
                cart.pop(i)
                break
        session["cart"] = cart
        session.modified = True
    return redirect(url_for("cart"))


# ------------------------------
# Checkout Page
# ------------------------------
@app.route("/checkout")
def checkout():
    cart = session.get("cart", [])
    total = sum([item["price"] * item["quantity"] for item in cart]) if cart else 0
    return render_template("checkout.html", cart=cart, total=total)


# ------------------------------
# Clear Cart
# ------------------------------
@app.route("/clear_cart")
def clear_cart():
    session.pop("cart", None)
    return redirect(url_for("index"))


# ------------------------------
# Place Order (Save to Excel)
# ------------------------------
@app.route("/place_order", methods=["POST"])
def place_order():
    # 📝 User details form se
    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    address = request.form.get("address")

    # 🛒 Cart aur total
    cart = session.get("cart", [])
    total = sum([item["price"] * item["quantity"] for item in cart]) if cart else 0

    if not cart:
        return redirect(url_for("cart"))

    filename = "orders.xlsx"   # Save Excel file in order history

    # Cart ke sabhi items ko ek ek row me save ho rha hai
    order_data = []
    for item in cart:
        order_data.append({
            "Customer Name": name,
            "Email": email,
            "Phone": phone,
            "Address": address,
            "Item Name": item["name"],
            "Price": item["price"],
            "Quantity": item["quantity"],
            "Total Amount": total
        })

    new_df = pd.DataFrame(order_data)

    # Agar file already exist karti hai then append karenge
    if os.path.exists(filename):
        old_df = pd.read_excel(filename)
        final_df = pd.concat([old_df, new_df], ignore_index=True)
    else:
        final_df = new_df

    # Save file in excel
    final_df.to_excel(filename, index=False, engine="openpyxl")

    # Cart clear after order
    session.pop("cart", None)

    return render_template("order_confirmation.html", name=name, total=total)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        # Get data from the form
        fname = request.form.get("fname")
        lname = request.form.get("lname")
        gender = request.form.get("gender")
        contact = request.form.get("contact")
        raw_password = request.form.get("password")
        
        # Combine date of birth fields
        dob = f"{request.form.get('day')}-{request.form.get('month')}-{request.form.get('year')}"
        
        # Hash the password for security 
        hashed_password = generate_password_hash(raw_password, method='pbkdf2:sha256')
        
        user_data = {
            "First Name": [fname],
            "Last Name": [lname],
            "DOB": [dob],
            "Gender": [gender],
            "Contact": [contact], # This will be the unique identifier (username)
            "PasswordHash": [hashed_password] # Store the secure hash
        }
        
        new_user_df = pd.DataFrame(user_data)
        filename = "users.xlsx"
        
        # Append data to the Excel file
        if os.path.exists(filename):
            old_df = pd.read_excel(filename)
            final_df = pd.concat([old_df, new_user_df], ignore_index=True)
        else:
            final_df = new_user_df

        final_df.to_excel(filename, index=False, engine="openpyxl")
        
        print(f"New User Registered: {fname} {lname}, Contact: {contact}. Data saved to {filename}")
        
        # Redirect to login page after successful registration
        return redirect(url_for("login"))

    return render_template("signup.html")


# ------------------------------
# Login Route - Validation against Excel
# ------------------------------
def get_user_data():
    """Helper function to load user data from users.xlsx."""
    filename = "users.xlsx"
    if os.path.exists(filename):
        return pd.read_excel(filename)
    return pd.DataFrame() # Return empty DataFrame if file doesn't exist

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # Assuming login.html sends 'username' (which is 'Contact' in our DB) and 'password'
        username = request.form.get("username")
        password = request.form.get("password")
        
        # Load user data
        users_df = get_user_data()
        
        # 1. Find the user by Contact/Username
        user_match = users_df[users_df["Contact"] == username]
        
        if not user_match.empty:
            # User found
            user = user_match.iloc[0]
            stored_hash = user["PasswordHash"]
            
            # 2. Verify the hashed password 
            if check_password_hash(stored_hash, password):
                # Login Successful!
                session["user"] = {
                    "username": user["Contact"],
                    "name": user["First Name"],
                    "is_authenticated": True
                }
                print(f"User {user['First Name']} logged in successfully.")
                return redirect(url_for("index"))
            else:
                # Password incorrect
                error_message = "Invalid username or password."
        else:
            # User not found
            error_message = "Invalid username or password."
            
        # If login fails, re-render the login page with an error
        return render_template("login.html", error=error_message)

    # GET Request: Display the login form
    return render_template("login.html")


# ------------------------------
# Run Flask App
# ------------------------------
if __name__ == "__main__":
    app.run(debug=True)
