import os, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.getenv("TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
SHEET_URL = os.getenv("SHEET_URL")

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

def save_order(product, phone, location, from_num):
    if not SHEET_URL:
        print("SHEET_URL not set, skipping", flush=True)
        return
    try:
        r = requests.post(SHEET_URL, json={
            "name": product["name"], "price": product["price"], "place": product["place"],
            "phone": phone, "location": location, "from": from_num
        }, timeout=15)
        print(f"SHEET STATUS: {r.status_code} {r.text}", flush=True)
    except Exception as e:
        print(f"SHEET ERROR: {e}", flush=True)

def product_list():
    return "\n".join([f"{i}. {p['name']} - {p['price']} - {p['place']}" for i, p in enumerate(PRODUCTS, 1)])

def handle(to, text):
    t = text.strip().lower()
    s = sessions.get(to, {})

    if t == "more":
        return "Chichewa Lesson 1:\n\nMoni = Hello\nZikomo = Thank you\nChimanga = Maize\n\nReply 'more' for Lesson 2."

    if s.get("stage") == "ask_phone":
        sessions[to] = {"stage": "ask_location", "product": s.get("product"), "phone": text.strip()}
        return "Now send your LOCATION (or share location pin)."

    if s.get("stage") == "ask_location":
        p = PRODUCTS[s['product']]
        phone = s.get("phone", "")
        save_order(p, phone, text, to)
        sessions.pop(to, None)
        return f"Done!\n\nOrder: {p['name']}\nPrice: {p['price']}\nFrom: {p['place']}\nPhone: {phone}\nLocation: {text}\n\nWe will call you to confirm. Moni!"

    if s.get("stage") == "confirm":
        if t == "yes":
            sessions[to] = {"stage": "ask_phone", "product": s["product"]}
            return "Confirmed! Send your PHONE NUMBER for us to call you."
        sessions.pop(to, None)
        return "Cancelled. Send Hi to start again."

    if s.get("stage") == "choose_product":
        if t in ["1", "2", "3"]:
            idx = int(t) - 1
            p = PRODUCTS[idx]
            sessions[to] = {"stage": "confirm", "product": idx}
            return f"You chose: {p['name']}\nPrice: {p['price']}\nPlace: {p['place']}\n\nReply YES to order."
        return f"Reply 1, 2 or 3:\n\n{product_list()}"

    if t in ["moni", "molo", "hi", "hello", "hey"]:
        sessions[to] = {"stage": "lang"}
        return "Choose language:\n\n1 Chichewa\n2 English"

    if s.get("stage") == "lang":
        if t == "1":
            sessions[to] = {"stage": "role_chichewa"}
            return "Takulanidirani Ku Tigulane Mbewu.\n\nMukufuna:\n\n1 Ogulitsa (Seller)\n2 Ogula (Buyer)"
        if t == "2":
            sessions[to] = {"stage": "role"}
            return "Welcome to Tigulane Mbewu\n\nAre you:\n\n1 Seller\n2 Buyer"

    if s.get("stage") == "role_chichewa":
        if t == "2":
            sessions[to] = {"stage": "choose_product"}
            return f"Zogulitsa zathu:\n\n{product_list()}\n\nYankhani 1, 2 kapena 3"
        if t == "1":
            sessions[to] = {"stage": "seller"}
            return "Ogulitsa: lembani zanu motere:\n\nDzina - Mtengo - Malo\n\nExample: Chimanga 50kg - MKW 60000 - Lobi, Dedza"

    if s.get("stage") == "role":
        if t == "2":
            sessions[to] = {"stage": "choose_product"}
            return f"Our products:\n\n{product_list()}\n\nReply 1, 2 or 3 to choose."
        if t == "1":
            sessions[to] = {"stage": "seller"}
            return "Seller: list your product like this:\n\nName - Price - Place\n\nExample: Chimanga 50kg - MKW 60000 - Lobi, Dedza"

    if s.get("stage") == "seller":
        sessions.pop(to, None)
        return f"Listed!\n\n{text}\n\nSend Hi to see menu again."

    sessions[to] = {"stage": "lang"}
    return "Choose language:\n\n1 Chichewa\n2 English"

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
