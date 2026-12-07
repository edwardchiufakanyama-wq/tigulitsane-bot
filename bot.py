import os
import requests
from flask import Flask, request, jsonify
app = Flask(__name__)
TOKEN = os.environ.get("TOKEN")
PHONE_ID = os.environ.get("PHONE_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "tigulitsane123")

products = [
    {"name": "Chimanga", "size": "50kg", "price": "MKW 60,000", "place": "Lobi, Dedza"},
    {"name": "Soya", "size": "50kg", "price": "MKW 70,000", "place": "Thete, Dedza"},
]

def send(to, text):
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    data = {"messaging_product": "whatsapp", "to": to, "text": {"body": text}}
    requests.post(url, headers=headers, json=data)

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        if request.args.get("hub.verify_token") == VERIFY_TOKEN:
            return request.args.get("hub.challenge")
        return "Wrong", 403

    data = request.json
    try:
        msg = data["entry"][0]["changes"][0]["value"]["messages"][0]
        frm = msg["from"]
        text = msg["text"]["body"].strip()
    except:
        return jsonify({"status": "ok"})

    # Farmer add product
    if text.upper().startswith("ADD "):
        parts = text.split()
        # ADD Chimanga 50kg 60000 Lobi
        if len(parts) >= 5:
            name = parts[1]
            size = parts[2]
            price = "MKW " + parts[3]
            place = " ".join(parts[4:]) + ", Dedza"
            products.append({"name": name, "size": size, "price": price, "place": place})
            send(frm, f"Zikomo! Taika {name} {size} - {price} - {place}")
        else:
            send(frm, "Example: ADD Chimanga 50kg 60000 Lobi")
        return jsonify({"status": "ok"})

    # New buyer
    if text.lower() in ["hi", "hello", "monile", "yewo"]:
        send(frm, "Monile! Welcome to TigulitsaneMbewu.\n\nMukufuna chiyankhulo chanji?\n1. Chichewa\n2. English\n\nReply 1 or 2")
    
    # Chichewa list
    elif text == "1":
        lst = "Zikomo! Awa ndi malonda a lero:\n\n"
        for i, p in enumerate(products, 1):
            lst += f"{i}. {p['name']} - {p['size']} - {p['price']} - {p['place']}\n"
        lst += "\nYankhani 1 kapena 2 kuti mugule.\nMlimi adzakuyimbirani."
        send(frm, lst)

    # English list
    elif text == "2":
        lst = "Thank you! Today's products:\n\n"
        for i, p in enumerate(products, 1):
            lst += f"{i}. {p['name']} - {p['size']} - {p['price']} - {p['place']}\n"
        lst += "\nReply 1 or 2 to order.\nFarmer will call you."
        send(frm, lst)

    # Order
    elif text.isdigit() and int(text) <= len(products):
        p = products[int(text)-1]
        send(frm, f"Tazolandira! Mlimi wa ku {p['place']} adzakuyimbirani.\nMtengo: {p['price']}\nZikomo!")

    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
