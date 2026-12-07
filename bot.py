import os, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.getenv("TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
SHEET_URL = os.getenv("SHEET_URL")
OWNER_NUMBER = os.getenv("OWNER_NUMBER", "").strip()
SHOP_NAME = "Tigulane Mbewu"

PRODUCTS = [
    {"name": "Chimanga 50kg", "price": "MKW 60 000", "place": "Lobi, Dedza"},
    {"name": "Mtedza 50kg", "price": "MKW 120 000", "place": "Thete, Dedza"},
    {"name": "Soya 50kg", "price": "MKW 90 000", "place": "Chimbiya, Dedza"},
]

sessions = {}

def send_message(to, text):
    print(f"SENDING to {to}: {text}", flush=True)
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    r = requests.post(url, headers=headers, json=payload, timeout=15)
    print(f"META STATUS: {r.status_code} BODY: {r.text}", flush=True)

def alert_owner(text):
    if OWNER_NUMBER:
        send_message(OWNER_NUMBER, text)
    else:
        print("OWNER_NUMBER not set, alert skipped", flush=True)

def save_to_sheet(payload):
    if not SHEET_URL:
        print("SHEET_URL not set, skipping", flush=True)
        return
    try:
        r = requests.post(SHEET_URL, json=payload, timeout=15)
        print(f"SHEET STATUS: {r.status_code} {r.text}", flush=True)
    except Exception as e:
        print(f"SHEET ERROR: {e}", flush=True)

def save_order(product, phone, location, from_num, extra=""):
    save_to_sheet({
        "type": "order",
        "name": product["name"], "price": product["price"], "place": product["place"],
        "phone": phone, "location": location, "from": from_num, "extra": extra
    })
    alert_owner(f"🔔 New Order:\n{product['name']} - {product['price']}\nPhone: {phone}\nLocation: {location}\nFrom: {from_num}\n{extra}")

def save_signup(kind, data):
    save_to_sheet({"type": kind, **data})
    if kind == "buyer":
        alert_owner(f"🔔 New Buyer Signup:\n{data.get('first_name','')} {data.get('surname','')}\nPhone: {data.get('phone','')}\nVillage: {data.get('village','')}\nWants: {data.get('product','')} x{data.get('qty','')}\nHow soon: {data.get('how_soon','')}\nPayment: {data.get('payment','')}")
    else:
        alert_owner(f"🔔 New Seller Signup:\n{data.get('first_name','')} {data.get('surname','')}\nBusiness: {data.get('business','')}\nPhone: {data.get('phone','')}\nArea: {data.get('village','')}\nSells: {data.get('product','')}")

def product_list():
    return "\n".join([f"{i}. {p['name']} - {p['price']} - {p['place']}" for i, p in enumerate(PRODUCTS, 1)])

def handle(to, text):
    t = text.strip().lower()
    s = sessions.get(to, {"stage": "start"})
    d = s.get("data", {})

    if t in ["hi", "hello", "moni", "start"]:
        sessions[to] = {"stage": "role", "data": {"phone": to}}
        return f"Welcome to {SHOP_NAME} 🇲🇼\n\nAre you:\n\n1 Buyer\n2 Seller"

    if s.get("stage") == "role":
        if t == "1":
            sessions[to] = {"stage": "b_first", "data": d}
            return "Buyer signup (1 min)\n\nStep 1: Your first name?"
        if t == "2":
            sessions[to] = {"stage": "s_first", "data": d}
            return "Seller signup (1 min)\n\nStep 1: Your first name?"
        return "Reply 1 = Buyer\nReply 2 = Seller"

    # BUYER
    if s.get("stage") == "b_first":
        d["first_name"] = text.strip(); sessions[to] = {"stage": "b_surname", "data": d}
        return "Step 2: Your surname?"
    if s.get("stage") == "b_surname":
        d["surname"] = text.strip(); sessions[to] = {"stage": "b_village", "data": d}
        return f"Step 3: Is {to} your correct WhatsApp number?\nReply YES or type a different number"
    if s.get("stage") == "b_village":
        if t != "yes":
            d["phone"] = text.strip()
        sessions[to] = {"stage": "b_area", "data": d}
        return "Step 4: Your Village / Area / District?"
    if s.get("stage") == "b_area":
        d["village"] = text.strip(); sessions[to] = {"stage": "b_product", "data": d}
        return f"Step 5: What do you want to buy?\n\n{product_list()}\n\nReply 1, 2 or 3"
    if s.get("stage") == "b_product":
        if t not in ["1", "2", "3"]:
            return f"Reply 1, 2 or 3:\n\n{product_list()}"
        d["product"] = PRODUCTS[int(t)-1]["name"]; d["product_idx"] = int(t)-1
        sessions[to] = {"stage": "b_qty", "data": d}
        return "Step 6: How many?"
    if s.get("stage") == "b_qty":
        d["qty"] = text.strip(); sessions[to] = {"stage": "b_soon", "data": d}
        return "Step 7: How soon?\n\n1 Today\n2 This Week\n3 This Month\n4 Just Browsing"
    if s.get("stage") == "b_soon":
        d["how_soon"] = {"1": "Today", "2": "This Week", "3": "This Month", "4": "Just Browsing"}.get(t, text.strip())
        sessions[to] = {"stage": "b_pay", "data": d}
        return "Step 8: How will you pay?\n\n1 Airtel Money\n2 TNM Mpamba\n3 Cash on Delivery\n\nWe will NEVER ask for your PIN or OTP."
    if s.get("stage") == "b_pay":
        d["payment"] = {"1": "Airtel Money", "2": "TNM Mpamba", "3": "Cash on Delivery"}.get(t, text.strip())
        save_signup("buyer", d.copy())
        sessions[to] = {"stage": "o_confirm", "data": d}
        return f"Thanks {d['first_name']}, you're registered ✅\n\nYou want: {d['product']} x{d['qty']} - {d['how_soon']}\n\nReply YES to ORDER now, or MENU to browse"

    # SELLER
    if s.get("stage") == "s_first":
        d["first_name"] = text.strip(); sessions[to] = {"stage": "s_surname", "data": d}
        return "Step 2: Your surname?"
    if s.get("stage") == "s_surname":
        d["surname"] = text.strip(); sessions[to] = {"stage": "s_business", "data": d}
        return "Step 3: Your business / shop name?"
    if s.get("stage") == "s_business":
        d["business"] = text.strip(); sessions[to] = {"stage": "s_area", "data": d}
        return "Step 4: Your Village / Area / District?"
    if s.get("stage") == "s_area":
        d["village"] = text.strip(); sessions[to] = {"stage": "s_product", "data": d}
        return f"Step 5: What do you sell?\n\n{product_list()}\n\nReply 1, 2 or 3"
    if s.get("stage") == "s_product":
        d["product"] = PRODUCTS[int(t)-1]["name"] if t in ["1", "2", "3"] else text.strip()
        save_signup("seller", d.copy())
        sessions.pop(to, None)
        return f"Thanks {d['first_name']}, you're registered as a Seller ✅\nWe will contact you when a buyer needs {d['product']} in {d['village']}."

    # ORDER
    if s.get("stage") == "o_confirm":
        if t == "yes":
            sessions[to] = {"stage": "ask_location", "data": d}
            return "Order started! Send your LOCATION (or share location pin)."
        sessions.pop(to, None)
        return f"Our products:\n\n{product_list()}\n\nReply 1, 2 or 3 to choose."

    if s.get("stage") == "ask_location":
        p = PRODUCTS[d["product_idx"]]
        phone = d.get("phone", to)
        extra = f"Qty: {d.get('qty','')} | How soon: {d.get('how_soon','')} | Payment: {d.get('payment','')} | Buyer: {d.get('first_name','')} {d.get('surname','')}"
        save_order(p, phone, text.strip(), to, extra)
        sessions.pop(to, None)
        return f"Done! Order received ✅\n\n{p['name']} x{d.get('qty','')}\n{p['price']}\nPhone: {phone}\nLocation: {text.strip()}\n\nWe will call you to confirm. Zikomo!"

    sessions[to] = {"stage": "start"}
    return f"Welcome to {SHOP_NAME}\nReply HI to start\n\n{product_list()}"

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        if request.args.get("hub.verify_token") == VERIFY_TOKEN:
            return request.args.get("hub.challenge"), 200
        return "no", 403
    data = request.get_json(force=True, silent=True) or {}
    print(f"PAYLOAD: {data}", flush=True)
    try:
        value = data["entry"][0]["changes"][0]["value"]
        if "messages" not in value:
            return jsonify({"status": "ok"}), 200
        msg = value["messages"][0]
        from_num = msg["from"]
        text = msg.get("text", {}).get("body", "").strip()
        print(f"MSG from={from_num} text={text}", flush=True)
        send_message(from_num, handle(from_num, text))
    except Exception as e:
        print(f"WEBHOOK ERROR: {e}", flush=True)
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 10000)))
