import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "ilgulane123")
TOKEN = os.getenv("WHATSAPP_TOKEN") or os.getenv("META_TOKEN") or os.getenv("TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
SHEET_URL = os.getenv("SHEET_URL", "")

GRAPH_URL = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"

sessions = {}

PRODUCTS = [
    {"name": "Chimanga 50kg", "price": "MKW 60 000", "variety": "Lobi, Dedza"},
    {"name": "Mtedza 50kg", "price": "MKW 120 000", "variety": "Thete, Dedza"},
]

def send_message(to, text):
    if not TOKEN or not PHONE_NUMBER_ID:
        print("Missing WHATSAPP_TOKEN or PHONE_NUMBER_ID", flush=True)
        return
    r = requests.post(GRAPH_URL, json={
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text}
    }, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=15)
    print(f"WA SEND {r.status_code}", flush=True)

def save_order(data):
    if not SHEET_URL:
        print("SHEET ERROR: SHEET_URL not set", flush=True)
        return
    try:
        r = requests.post(SHEET_URL, json=data, timeout=20)
        print(f"SHEET STATUS: {r.status_code}", flush=True)
    except Exception as e:
        print(f"SHEET ERROR: {e}", flush=True)

def menu_text():
    lines = ["Welcome to Ilgulane Mbewu! 🌽", "Choose a product:"]
    for i, p in enumerate(PRODUCTS, 1):
        lines.append(f"{i}. {p['name']} - {p['price']}")
    lines.append("Reply with the number.")
    return "\n".join(lines)

def handle(from_num, text):
    s = sessions.setdefault(from_num, {"step": "menu"})
    t = text.strip().lower()

    if t in ["hi", "hello", "chabwino", "menu", "start"]:
        s["step"] = "menu"
        return menu_text()

    if s["step"] == "menu":
        if t in ["1", "2"]:
            p = PRODUCTS[int(t) - 1]
            s["product"] = p
            s["step"] = "confirm"
            return f"You chose: {p['name']} - {p['price']}\n\nReply YES to confirm, or MENU to go back."
        return "Please reply 1 or 2.\n\n" + menu_text()

    if s["step"] == "confirm":
        if t == "yes":
            s["step"] = "phone"
            return "Confirmed! ✅\n\nWhat is your phone number?"
        if t == "menu":
            s["step"] = "menu"
            return menu_text()
        return "Reply YES to confirm or MENU to go back."

    if s["step"] == "phone":
        s["phone"] = text.strip()
        s["step"] = "location"
        return "Got it. What is your location / village?"

    if s["step"] == "location":
        s["location"] = text.strip()
        p = s["product"]
        save_order({
            "product": p["name"],
            "price": p["price"],
            "variety": p["variety"],
            "phone": s.get("phone", ""),
            "location": s["location"],
            "from": from_num
        })
        sessions[from_num] = {"step": "menu"}
        return f"Done! ✅\n\nOrder: {p['name']}\nPrice: {p['price']}\nPhone: {s.get('phone','')}\nLocation: {s['location']}\n\nWe will contact you soon. Reply HI for a new order."

    s["step"] = "menu"
    return menu_text()

@app.route("/")
def home():
    return "Ilgulane Mbewu bot is running", 200

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if mode == "subscribe" and token == VERIFY_TOKEN:
            return challenge, 200
        return "Forbidden", 403

    data = request.get_json(force=True)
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
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
