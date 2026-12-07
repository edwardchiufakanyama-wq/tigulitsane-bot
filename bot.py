from flask import Flask, request, jsonify
import requests, os

app = Flask(__name__)
TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_ID = os.environ.get("PHONE_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "Tigulitsane123")

products = [
    {"name": "Chimanga", "size": "50kg", "price": "MKW 60,000", "place": "Lobi, Dedza"},
    {"name": "Soya Beans", "size": "10kg", "price": "MKW 15,000", "place": "Lobi, Dedza"},
]

def send(to, text):
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    data = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    requests.post(url, headers=headers, json=data)

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    if request.method == 'GET':
        if request.args.get('hub.verify_token') == VERIFY_TOKEN:
            return request.args.get('hub.challenge'), 200
        return "Forbidden", 403
    try:
        data = request.json
        msg = data["entry"][0]["changes"][0]["value"]["messages"][0]
        frm = msg["from"]
        print("MSG:", msg.get("type"), msg.get("text", {}).get("body", ""))
        if msg.get("type") == "location":
            loc = msg["location"]
            send(frm, f"Zikomo! Order saved. Location: {loc.get('name','')} {loc.get('latitude')},{loc.get('longitude')}. Farmer will call you.")
            return jsonify({"status": "ok"})
        text = msg["text"]["body"].strip()
        low = text.lower()
        if low.startswith("add "):
            parts = text[4:].split("|")
            if len(parts) == 4:
                products.append({"name": parts[0].strip(), "size": parts[1].strip(), "price": parts[2].strip(), "place": parts[3].strip()})
                send(frm, "Zikomo! Product added.")
            return jsonify({"status": "ok"})
        if low in ["hi", "hello", "monile", "molo", "yewo", "hey"]:
            send(frm, "Monile! Welcome to Tigulitsane\nReply CHICHEWA or ENGLISH")
            return jsonify({"status": "ok"})
        if low in ["chichewa", "ny"]:
            lst = "Zikomo! Awa ndi malonda:\n\n"
            for i, p in enumerate(products, 1):
                lst += f"{i}. {p['name']} - {p['size']} - {p['price']} - {p['place']}\n"
            lst += "\nYankhani 1 kapena 2 kuti mugule, kenako tumizani location 📍"
            send(frm, lst)
            return jsonify({"status": "ok"})
        if low == "english":
            lst = "Thank you! Today's products:\n\n"
            for i, p in enumerate(products, 1):
                lst += f"{i}. {p['name']} - {p['size']} - {p['price']} - {p['place']}\n"
            lst += "\nReply 1 or 2 to order, then send location 📍"
            send(frm, lst)
            return jsonify({"status": "ok"})
        if text.isdigit() and 1 <= int(text) <= len(products):
            p = products[int(text)-1]
            send(frm, f"Wapemphana! {p['name']} - {p['price']}\nNow send your location pin 📍")
            return jsonify({"status": "ok"})
        send(frm, "Monile! Reply HI to start.")
        return jsonify({"status": "ok"})
    except Exception as e:
        print("Error:", e)
        return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
