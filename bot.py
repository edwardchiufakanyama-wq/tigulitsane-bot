import os
from flask import Flask, request, jsonify

app = Flask(__name__)

SHOP_NAME = os.getenv("SHOP_NAME", "Tigulane Mbewu")
OWNER_NUMBER = os.getenv("OWNER_NUMBER", "").strip()

PRODUCTS = {
    "1": {"name": "Chimanga 50kg", "price": 60000, "variety": "Lobi, Dedza"},
    "2": {"name": "Mtedza 50kg", "price": 120000, "variety": "Thete, Dedza"},
    "3": {"name": "Chimanga 25kg", "price": 32000, "variety": "Lobi, Dedza"},
}

# temporary in-memory storage - replace with your Sheet functions
users = {}   # phone -> {step, data}
buyers = []
sellers = []
orders = []

def send_message(to, body):
    # KEEP YOUR EXISTING send_message function here
    # e.g. your Twilio / WhatsApp Cloud API call
    pass

def alert_owner(text):
    if OWNER_NUMBER:
        send_message(OWNER_NUMBER, text)

def save_buyer(data):
    buyers.append(data)
    # TODO: add your Google Sheet append for "Buyers" tab here
    alert_owner(f"🔔 New Buyer Signup:\nName: {data['first_name']} {data['surname']}\nPhone: {data['phone']}\nVillage: {data['village']}\nWants: {data['product']} x{data['qty']}\nHow soon: {data['how_soon']}\nPayment: {data['payment']}")

def save_seller(data):
    sellers.append(data)
    alert_owner(f"🔔 New Seller Signup:\nName: {data['first_name']} {data['surname']}\nBusiness: {data['business']}\nPhone: {data['phone']}\nArea: {data['village']}\nSells: {data['product']}")

def save_order(data):
    orders.append(data)
    alert_owner(f"🔔 New Order:\n{data['product']} x{data['qty']}\nTotal: MKW {data['total']:,}\nName: {data['name']}\nPhone: {data['phone']}\nLocation: {data['location']}")

def product_menu():
    lines = [f"{k}. {v['name']} - MKW {v['price']:,} ({v['variety']})" for k, v in PRODUCTS.items()]
    return "\n".join(lines)

@app.route("/webhook", methods=["POST"])
def webhook():
    # ADAPT these 2 lines to your existing code:
    # data = request.get_json(force=True)
    # phone = data["..."] ; text = data["..."].strip()
    phone = "265000000000"  # placeholder
    text = ""               # placeholder

    u = users.setdefault(phone, {"step": "start", "data": {"phone": phone}})

    # --- START ---
    if u["step"] == "start":
        if text.lower() in ["hi", "hello", "start"]:
            u["step"] = "choose_role"
            send_message(phone, f"Welcome to {SHOP_NAME} 🇲🇼\n\nAre you a BUYER or SELLER?\nReply 1 = Buyer\nReply 2 = Seller")
            return jsonify({"status": "ok"})

    if u["step"] == "choose_role":
        if text == "1":
            u["step"] = "b_first"; send_message(phone, "Buyer signup (1 min)\n\nStep 1: Your first name?")
        elif text == "2":
            u["step"] = "s_first"; send_message(phone, "Seller signup (1 min)\n\nStep 1: Your first name?")
        else:
            send_message(phone, "Reply 1 = Buyer\nReply 2 = Seller")
        return jsonify({"status": "ok"})

    # --- BUYER ---
    if u["step"] == "b_first":
        u["data"]["first_name"] = text; u["step"] = "b_surname"
        send_message(phone, "Step 2: Your surname?"); return jsonify({"status": "ok"})

    if u["step"] == "b_surname":
        u["data"]["surname"] = text; u["step"] = "b_village"
        send_message(phone, f"Step 3: Is this your WhatsApp number correct? {phone}\nReply YES or type a different number"); return jsonify({"status": "ok"})

    if u["step"] == "b_village":
        if text.upper() != "YES":
            u["data"]["phone"] = text
        u["step"] = "b_area"; send_message(phone, "Step 4: Your Village / Area / District?"); return jsonify({"status": "ok"})

    if u["step"] == "b_area":
        u["data"]["village"] = text; u["step"] = "b_product"
        send_message(phone, f"Step 5: What do you want to buy?\n{product_menu()}\nReply 1, 2 or 3"); return jsonify({"status": "ok"})

    if u["step"] == "b_product":
        if text not in PRODUCTS:
            send_message(phone, "Please reply 1, 2 or 3"); return jsonify({"status": "ok"})
        u["data"]["product"] = PRODUCTS[text]["name"]; u["data"]["price"] = PRODUCTS[text]["price"]
        u["step"] = "b_qty"; send_message(phone, "Step 6: How many?"); return jsonify({"status": "ok"})

    if u["step"] == "b_qty":
        u["data"]["qty"] = text; u["step"] = "b_soon"
        send_message(phone, "Step 7: How soon do you need it?\n1 = Today\n2 = This Week\n3 = This Month\n4 = Just Browsing"); return jsonify({"status": "ok"})

    if u["step"] == "b_soon":
        u["data"]["how_soon"] = {"1":"Today","2":"This Week","3":"This Month","4":"Just Browsing"}.get(text, text)
        u["step"] = "b_pay"
        send_message(phone, "Step 8: How will you pay?\n1 = Airtel Money\n2 = TNM Mpamba\n3 = Cash on Delivery\n\nWe will NEVER ask for your PIN or OTP."); return jsonify({"status": "ok"})

    if u["step"] == "b_pay":
        u["data"]["payment"] = {"1":"Airtel Money","2":"TNM Mpamba","3":"Cash on Delivery"}.get(text, text)
        save_buyer(u["data"].copy())
        u["step"] = "o_confirm"
        send_message(phone, f"Thanks {u['data']['first_name']}, you're registered ✅\n\nYou want: {u['data']['product']} x{u['data']['qty']} - {u['data']['how_soon']}\n\nWant to ORDER now?\nReply YES to order, or MENU to browse"); return jsonify({"status": "ok"})

    # --- SELLER ---
    if u["step"] == "s_first":
        u["data"]["first_name"] = text; u["step"] = "s_surname"
        send_message(phone, "Step 2: Your surname?"); return jsonify({"status": "ok"})

    if u["step"] == "s_surname":
        u["data"]["surname"] = text; u["step"] = "s_business"
        send_message(phone, "Step 3: Your business / shop name?"); return jsonify({"status": "ok"})

    if u["step"] == "s_business":
        u["data"]["business"] = text; u["step"] = "s_area"
        send_message(phone, "Step 4: Your Village / Area / District?"); return jsonify({"status": "ok"})

    if u["step"] == "s_area":
        u["data"]["village"] = text; u["step"] = "s_product"
        send_message(phone, f"Step 5: What do you sell?\n{product_menu()}\nReply 1, 2 or 3"); return jsonify({"status": "ok"})

    if u["step"] == "s_product":
        u["data"]["product"] = PRODUCTS.get(text, {}).get("name", text)
        save_seller(u["data"].copy())
        u["step"] = "start"
        send_message(phone, f"Thanks {u['data']['first_name']}, you're registered as a Seller ✅\nWe will contact you when a buyer needs {u['data']['product']} in {u['data']['village']}."); return jsonify({"status": "ok"})

    # --- ORDER ---
    if u["step"] == "o_confirm":
        if text.upper() == "YES":
            total = int(u["data"]["price"]) * int(u["data"]["qty"])
            u["data"]["total"] = total; u["data"]["name"] = f"{u['data']['first_name']} {u['data']['surname']}"
            u["data"]["location"] = u["data"]["village"]
            save_order(u["data"].copy())
            u["step"] = "start"
            send_message(phone, f"Order received ✅\n{u['data']['product']} x{u['data']['qty']}\nTotal: MKW {total:,}\n\nWe will call you shortly to confirm delivery. Type MENU for products."); return jsonify({"status": "ok"})
        else:
            u["step"] = "start"; send_message(phone, f"Our products:\n{product_menu()}"); return jsonify({"status": "ok"})

    send_message(phone, f"Welcome to {SHOP_NAME}\nReply HI to start\n\n{product_menu()}")
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
