import os, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.getenv("TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

PRODUCTS = [
    {"name": "Chimanga 50kg", "price": "MKW 60 000", "place": "Lobi, Dedza"},
    {"name": "Mtedza 50kg", "price": "MKW 120 000", "place": "Thete, Dedza"},
    {"name": "Soya 50kg", "price": "MKW 90 000", "place": "Chimbiya, Dedza"},
]

sessions = {}  # phone -> {"stage": "...", "product": 0}

def send_message(to, text):
    print(f"SENDING to {to}: {text}", flush=True)
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    r = requests.post(url, headers=headers, json=payload, timeout=15)
    print(f"META STATUS: {r.status_code} BODY: {r.text}", flush=True)

def product_list():
    lines = []
    for i, p in enumerate(PRODUCTS, 1):
        lines.append(f"{i}. {p['name']} - {p['price']} - {p['place']}")
    return "\n".join(lines)

def handle(to, text):
    t = text.strip().lower()
    s = sessions.get(to, {})

    # Order confirmed -> ask phone
    if s.get("stage") == "ask_phone":
        sessions[to] = {"stage": "ask_location", "product": s.get("product")}
        return f"Thank you! You ordered: {PRODUCTS[s['product']]['name']} - {PRODUCTS[s['product']]['price']}\n\nNow send your LOCATION (or share location pin)."

    if s.get("stage") == "ask_location":
        p = PRODUCTS[s['product']]
        sessions.pop(to, None)
        return f"Done!\n\nOrder: {p['name']}\nPrice: {p['price']}\nFrom: {p['place']}\nPhone: {text}\nLocation: {text}\n\nWe will call you to confirm. Moni!"

    if s.get("stage") == "confirm":
        if t == "yes":
            sessions[to] = {"stage": "ask_phone", "product": s["product"]}
            return "Confirmed! Send your PHONE NUMBER for us to call you."
        else:
            sessions.pop(to, None)
            return "Cancelled. Send Moni to start again."

    if s.get("stage") == "choose_product":
        if t in ["1", "2", "3"]:
            idx = int(t) - 1
            p = PRODUCTS[idx]
            sessions[to] = {"stage": "confirm", "product": idx}
            return f"You chose: {p['name']}\nPrice: {p['price']}\nPlace: {p['place']}\n\nReply YES to order."
        return f"Reply 1, 2 or 3:\n\n{product_list()}"

    # Start
    if t in ["moni", "molo", "hi", "hello", "hey"]:
        sessions[to] = {"stage": "lang"}
        return "Moni! Tigulane Mbebu\n\n1 English\n2 Chichewa"

    if s.get("stage") == "lang":
        if t == "2":
            sessions.pop(to, None)
            return "Chichewa Lesson 1:\n\nMoni = Hello\nZikomo = Thank you\nChimanga = Maize\n\nReply 'more' for Lesson 2."
        if t == "1":
            sessions[to] = {"stage": "role"}
            return "Are you:\n\n1 Seller\n2 Buyer"

    if s.get("stage") == "role":
        if t == "2":
            sessions[to] = {"stage": "choose_product"}
            return f"Our products:\n\n{product_list()}\n\nReply 1, 2 or 3 to choose."
        if t == "1":
            sessions[to] = {"stage": "seller"}
            return "Seller: list your product like this:\n\nName - Price - Place\n\nExample: Chimanga 50kg - MKW 60000 - Lobi, Dedza"

    if s.get("stage") == "seller":
        sessions.pop(to, None)
        return f"Listed!\n\n{text}\n\nSend Moni to see menu again."

    if t == "more":
        return "Chichewa Lesson 2:\n\nMtedza = Groundnuts\nSoya = Soya beans\nDedza = Dedza\n\nReply 'more' for Lesson 3."

    # Fallback
    sessions[to] = {"stage": "lang"}
    return "Moni! Tigulane Mbebu\n\n1 English\n2 Chichewa"

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        if request.args.get("hub.verify_token") == VERIFY_TOKEN:
            return request.args.get("hub.challenge"), 200
        return "no", 403
    data = request.get_json(force=True, silent=True) or {}
    print(f"PAYLOAD: {data}", flush=True)
    try:
        msg = data["entry"][0]["changes"][0]["value"]["messages"][0]
        from_num = msg["from"]
        text = msg.get("text", {}).get("body", "").strip()
        print(f"MSG from={from_num} text={text}", flush=True)
        send_message(from_num, handle(from_num, text))
    except Exception as e:
        print(f"WEBHOOK ERROR: {e}", flush=True)
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 10000)))
