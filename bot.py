import os, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.getenv("TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

def send_message(to, text):
    print(f"SENDING to {to}: {text}", flush=True)
    print(f"PHONE_ID={PHONE_ID}, TOKEN_SET={bool(TOKEN)}", flush=True)
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    r = requests.post(url, headers=headers, json=payload, timeout=15)
    print(f"META STATUS: {r.status_code} BODY: {r.text}", flush=True)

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
        text = msg.get("text", {}).get("body", "").strip().lower()
        print(f"MSG from={from_num} text={text}", flush=True)
        reply = "Molo! Type 'chichewa' for lessons." if text == "molo" else f"You said: {text}"
        send_message(from_num, reply)
    except Exception as e:
        print(f"WEBHOOK ERROR: {e}", flush=True)
    return jsonify({"status": "ok"}), 200
