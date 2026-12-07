from flask import Flask, request, jsonify
import requests, os

app = Flask(__name__)

TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_ID = os.environ.get("PHONE_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "Tigulitsane123")
sessions = {}

products = [
    {"name": "Chimanga", "size": "10kg", "price": "MK4500", "place": "Area 25, Lilongwe"},
    {"name": "Mbeu", "size": "5kg", "price": "MK2800", "place": "Area 47, Lilongwe"},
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

        # LOCATION MESSAGE (must come before text)
        if msg.get("type") == "location":
            loc = msg["location"]
            sess = sessions.get(frm, {})
            p = sess.get("product")
            if p:
                send(frm, f"Zikomo! Order saved:\n{p['name']} - {p['price']}\nLocation: {loc.get('name','')} {loc.get('latitude')},{loc.get('longitude')}\nFarmer will call you.")
                sessions.pop(frm, None)
            else:
                send(frm, "Monile! Please choose a product first. Reply HI")
            return jsonify({"status": "ok"})

        text = msg["text"]["body"].strip()
        low = text.lower()

        # Farmer add product
        if low.startswith("add "):
            parts = text[4:].split("|")
            if len(parts) == 4:
                products.append({"name": parts[0].strip(), "size": parts[1].strip(), "price": parts[2].strip(), "place": parts[3].strip()})
                send(frm, "Zikomo! Product added.")
            else:
                send(frm, "Use: ADD name|size|price|place")
            return jsonify({"status": "ok"})

        # Start / restart
        if low in ["hi", "hello", "monile", "molo", "yewo", "hey"]:
            sessions[frm] = {"step": "lang"}
            send(frm, "Monile! Welcome to Tigulitsane\nMukufuna chiyankhulo chanji?\n1. Chichewa\n2. English\nReply 1 or 2")
            return jsonify({"status": "ok"})

        sess = sessions.get(frm, {"step": "lang"})
        step = sess.get("step", "lang")

        # Step 1: choose language
        if step == "lang" and text in ["1", "2"]:
            lang = "ny" if text == "1" else "en"
            sessions[frm] = {"step": "product", "lang": lang}
            lst = "Zikomo! Awa ndi malonda a lero:\n\n" if lang == "ny" else "Thank you! Today's products:\n\n"
            for i, p in enumerate(products, 1):
                lst += f"{i}. {p['name']} - {p['size']} - {p['price']} - {p['place']}\n"
            lst += "\nYankhani 1 kapena 2 kuti mugule.\nMlimi adzakuyimbirani." if lang == "ny" else "\nReply 1 or 2 to order.\nFarmer will call you."
            send(frm, lst)
            return jsonify({"status": "ok"})

        # Step 2: choose product
        if step == "product" and text.isdigit() and 1 <= int(text) <= len(products):
            p = products[int(text)-1]
            sessions[frm] = {"step": "location", "lang": sess.get("lang","en"), "product": p}
            send(frm, f"Wapemphana! {p['name']} - {p['price']}\nPlease send your location pin 📍")
            return jsonify({"status": "ok"})

        # Fallback
        send(frm, "Monile! Reply HI to start.")
        return jsonify({"status": "ok"})

    except Exception as e:
        print("Error:", e)
        return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
