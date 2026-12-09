import os, re, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
TOKEN = os.getenv("TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
SHEET_URL = os.getenv("SHEET_URL")
OWNER_NUMBER = os.getenv("OWNER_NUMBER", "").strip()
SHOP_NAME = "Tigulane Mbewu"
SELLER_FEE = 2500

BASE_URL = os.getenv("BASE_URL", "https://tz2zm.onrender.com").rstrip("/")
BOT_WHATSAPP = os.getenv("BOT_WHATSAPP", "265999000000").strip()
WA_LINK = f"https://wa.me/{BOT_WHATSAPP}?text=HI"

PRODUCTS = [
    {"name": "Chimanga 50kg", "price": "MKW 60 000", "price_num": 60000, "place": "Lobi, Dedza"},
    {"name": "Mtedza 50kg", "price": "MKW 120 000", "price_num": 120000, "place": "Thete, Dedza"},
    {"name": "Soya 50kg", "price": "MKW 90 000", "price_num": 90000, "place": "Chimbiya, Dedza"},
]
sessions = {}
registered = {}

def total_price(product_idx, qty_text):
    nums = re.findall(r"\d+", qty_text or "")
    qty = 1
    for n in nums:
        v = int(n)
        if v != 50:
            qty = v
            break
    return PRODUCTS[product_idx]["price_num"] * qty, qty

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

def save_to_sheet(payload):
    if not SHEET_URL:
        return
    try:
        r = requests.post(SHEET_URL, json=payload, timeout=15)
        print(f"SHEET STATUS: {r.status_code} {r.text}", flush=True)
    except Exception as e:
        print(f"SHEET ERROR: {e}", flush=True)

def check_registered(phone):
    phone = re.sub(r"\D", "", phone or "")
    variants = [phone]
    if phone.startswith("265"):
        variants.append("0" + phone[3:])
        variants.append("+" + phone)
    elif phone.startswith("0"):
        variants.append("265" + phone[1:])
    for v in variants:
        if v in registered:
            return registered[v]
    if not SHEET_URL:
        return None
    for v in variants:
        try:
            r = requests.get(SHEET_URL, params={"action": "check", "phone": v}, timeout=10)
            print(f"SHEET CHECK {v}: {r.status_code} {r.text}", flush=True)
            if r.status_code == 200:
                data = r.json()
                if data.get("found"):
                    reg = {"role": data.get("role", "buyer"), "data": data.get("data", {})}
                    registered[phone] = reg
                    return reg
        except Exception as e:
            print(f"SHEET CHECK ERROR: {e}", flush=True)
    return None

def get_all_from_sheet(action):
    if not SHEET_URL:
        return []
    try:
        r = requests.get(SHEET_URL, params={"action": action}, timeout=10)
        if r.status_code == 200:
            data = r.json()
            return data.get("items", []) if isinstance(data, dict) else []
    except Exception as e:
        print(f"SHEET LIST ERROR: {e}", flush=True)
    return []

def profile_link(phone):
    return f"{BASE_URL}/profile/{phone}" if BASE_URL else f"/profile/{phone}"

def profile_text(to, reg, lang):
    d = reg["data"]
    if reg["role"] == "seller":
        return f"👤 PROFILE YANU - OGULITSA ✅\n\nDzina: {d.get('first_name','')} {d.get('surname','')}\nBizinezi: {d.get('business','-')}\nKatundu: {d.get('product','-')}\nMtengo: {d.get('price','-')}\nMatumba: {d.get('qty_avail','-')}\nMalo: {d.get('village','-')}\nFoni: {d.get('phone', to)}\n\nLink: {profile_link(to)}" if lang == "ch" else f"👤 YOUR PROFILE - SELLER ✅\n\nName: {d.get('first_name','')} {d.get('surname','')}\nBusiness: {d.get('business','-')}\nProduct: {d.get('product','-')}\nPrice: {d.get('price','-')}\nQty: {d.get('qty_avail','-')}\nArea: {d.get('village','-')}\nPhone: {d.get('phone', to)}\n\nLink: {profile_link(to)}"
    return f"👤 PROFILE YANU - OGANA ✅\n\nDzina: {d.get('first_name','')} {d.get('surname','')}\nMalo: {d.get('village','-')}\nFoni: {d.get('phone', to)}\n\nLink: {profile_link(to)}" if lang == "ch" else f"👤 YOUR PROFILE - BUYER ✅\n\nName: {d.get('first_name','')} {d.get('surname','')}\nArea: {d.get('village','-')}\nPhone: {d.get('phone', to)}\n\nLink: {profile_link(to)}"

def product_list():
    return "\n".join([f"{i}. {p['name']} - {p['price']} - {p['place']}" + (f" - {p['qty_avail']} available" if p.get("qty_avail") else "") for i, p in enumerate(PRODUCTS, 1)])

def repeat_menu(lang):
    return "1 Kugula\nPROFILE Kuwona mbiri yanu\n2 Kumaliza" if lang == "ch" else "1 Order again\nPROFILE to see your profile\n2 End"

def handle(to, text):
    t = text.strip().lower()
    s = sessions.get(to, {"stage": "start"})
    d = s.get("data", {})
    lang = d.get("lang", "en")
    stage = s.get("stage")

    if t in ["profile", "my profile", "dashboard", "my details", "mbiri"]:
        reg = check_registered(to)
        if not reg:
            return "Mukusalebe kulembetsedwa. Lembani HI kuti muyambe." if lang == "ch" else "You're not registered yet. Reply HI to start."
        return profile_text(to, reg, lang)

    W = {
        "welcome": "Takulandirani ku Tigulane Mbewu 🇲🇼\n\nMukufuna:\n\n1 Kugula (Buyer)\n2 Kugulitsa (Seller)\n\nSindikizani PROFILE kuti muwone mbiri yanu" if lang == "ch" else f"Welcome to {SHOP_NAME} 🇲🇼\n\nAre you:\n\n1 Buyer\n2 Seller\n\nType PROFILE to see your profile",
        "first": "Step 1: Dzina lanu loyamba?" if lang == "ch" else "Step 1: Your first name?",
        "surname": "Step 2: Dzina lanu lachiwiri?" if lang == "ch" else "Step 2: Your surname?",
        "village": "Step 4: Mudzi / malo / district yanu?" if lang == "ch" else "Step 4: Your Village / Area / District?",
        "product": "Step 5: Mukufuna chani?\n\n" + product_list() + "\n\nYankhani 1, 2 kapena 3" if lang == "ch" else "Step 5: What do you want to buy?\n\n" + product_list() + "\n\nReply 1, 2 or 3",
        "s_product": "Step 5: Zikomo, lembani dzina la katundu amene mukugulitsa?\n\nMwachitsanzo: Mtedza 25kg" if lang == "ch" else "Step 5: Seller, type the name of the product you sell?\n\nExample: Mtedza 25kg",
        "qty": "Step 6: Matumba angati?" if lang == "ch" else "Step 6: How many?",
        "soon": "Step 7: Mukuwafuna liti?\n\n1 Lero\n2 Sabata ino\n3 Mwezi uno\n4 Ndikungoyang'ana" if lang == "ch" else "Step 7: How soon?\n\n1 Today\n2 This Week\n3 This Month\n4 Just Browsing",
        "pay": "Step 8: Mulipira ndi njira yotani?\n\n1 Airtel Money\n2 TNM Mpamba\n\nSitidzakufunsani PIN kapena OTP yanu." if lang == "ch" else "Step 8: How will you pay?\n\n1 Airtel Money\n2 TNM Mpamba\n\nWe will NEVER ask for your PIN or OTP.",
    }
    if t in ["hi", "hello", "moni", "start", "menu"]:
        sessions[to] = {"stage": "lang", "data": {"phone": to}}
        return "Choose language / Sankhani chilankhulo:\n\n1 Chichewa\n2 English"
    if stage == "lang":
        d["lang"] = "ch" if t == "1" else "en"
        d["phone"] = to
        reg = check_registered(to)
        if reg:
            sessions[to] = {"stage": "already", "data": d}
            name = reg["data"].get("first_name", "")
            role = "Ogulitsa (Seller)" if reg["role"] == "seller" else "Ogula (Buyer)"
            return f"Zikomo {name}, nambala yanu Ndiyolembetsedwa kale {role} ✅\n\n1 Pitirizani (Proceed)\n2 Lembetsani munthu wina (New person)\n\nSindikizani PROFILE kuti muwone mbiri yanu" if d["lang"] == "ch" else f"Welcome back {name}! You're already registered as {reg['role'].title()} ✅\n\n1 Proceed\n2 Register someone else\n\nType PROFILE to see your profile"
        sessions[to] = {"stage": "role", "data": d}
        return W["welcome"]
    if stage == "already":
        reg = check_registered(to)
        if not reg:
            sessions[to] = {"stage": "role", "data": d}
            return W["welcome"]
        if t == "1":
            d.update(reg["data"]); d["phone"] = to
            if reg["role"] == "buyer":
                sessions[to] = {"stage": "b_product", "data": d}; return W["product"]
            sessions[to] = {"stage": "repeat", "data": d}
            return f"Zikomo {d.get('first_name','')}, Ndinu Ogulitsa ✅\n\n{profile_text(to, reg, lang)}\n\n{repeat_menu(lang)}"
        sessions[to] = {"stage": "role", "data": d}; return W["welcome"]
    if stage == "role":
        if t == "1":
            sessions[to] = {"stage": "b_first", "data": d}; return W["first"]
        if t == "2":
            sessions[to] = {"stage": "s_first", "data": d}; return W["first"]
        return W["welcome"]
    if stage in ["b_first", "s_first"]:
        d["first_name"] = text.strip(); sessions[to] = {"stage": stage.replace("first", "surname"), "data": d}; return W["surname"]
    if stage in ["b_surname", "s_surname"]:
        d["surname"] = text.strip()
        if stage.startswith("b_"):
            sessions[to] = {"stage": "b_village", "data": d}
            return f"Step 3: Kodi {to} iyi ndi nambala yanu ya WhatsApp?\nYankhani EYA kapena lembani ina" if lang == "ch" else f"Step 3: Is {to} your correct WhatsApp number?\nReply YES or type a different number"
        sessions[to] = {"stage": "s_business", "data": d}
        return "Step 3: Dzina la bizinezi yanu?" if lang == "ch" else "Step 3: Your business / shop name?"
    if stage == "b_village":
        if t not in ["yes", "eya"]: d["phone"] = text.strip()
        sessions[to] = {"stage": "b_area", "data": d}; return W["village"]
    if stage == "s_business":
        d["business"] = text.strip(); sessions[to] = {"stage": "s_area", "data": d}; return W["village"]
    if stage in ["b_area", "s_area"]:
        d["village"] = text.strip()
        if stage.startswith("b_"):
            sessions[to] = {"stage": "b_product", "data": d}; return W["product"]
        sessions[to] = {"stage": "s_product", "data": d}; return W["s_product"]
    if stage in ["b_product", "s_product"]:
        if stage.startswith("s_") and t in ["end", "menu", "hi", "moni", "start"]:
            sessions.pop(to, None); return "Zikomo kwambiri! Mukhale ndi Tsiku bwino 👋" if lang == "ch" else "Zikomo! Session ended. Reply HI to start again 👋"
        if stage.startswith("b_") and t.isdigit() and 1 <= int(t) <= len(PRODUCTS):
            d["product"] = PRODUCTS[int(t)-1]["name"]; d["product_idx"] = int(t)-1
        elif stage.startswith("s_"):
            new_name = text.strip()
            PRODUCTS.append({"name": new_name, "price": "MKW -", "price_num": 0, "place": d.get("village", "")})
            d["product"] = new_name; d["product_idx"] = len(PRODUCTS)-1
            alert_owner(f"🆕 New product added by seller {d.get('first_name','')}:\n{new_name} - {d.get('village','')}")
        else:
            return W["product"]
        if stage.startswith("s_"):
            sessions[to] = {"stage": "s_price", "data": d}
            return "Step 5b: Mtengo wake ndi MKW zingati?\n\nLembani nambala yokha, mwachitsanzo: 60000" if lang == "ch" else "Step 5b: What is the price in MKW?\n\nType numbers only, example: 60000"
        sessions[to] = {"stage": "b_qty", "data": d}; return W["qty"]
    if stage == "s_price":
        nums = re.findall(r"\d+", text or "")
        if not nums: return "Chonde lembani mtengo, mwachitsanzo: 60000" if lang == "ch" else "Please type the price, example: 60000"
        price_num = int("".join(nums)); idx = d["product_idx"]
        PRODUCTS[idx]["price_num"] = price_num; PRODUCTS[idx]["price"] = f"MKW {price_num:,}"; d["price"] = PRODUCTS[idx]["price"]
        sessions[to] = {"stage": "s_qty", "data": d}
        return "Step 5c: Matumba angati muli nawo?\n\nLembani nambala yokha, mwachitsanzo: 5" if lang == "ch" else "Step 5c: How many bags do you have available?\n\nType numbers only, example: 5"
    if stage == "s_qty":
        nums = re.findall(r"\d+", text or "")
        if not nums: return "Chonde lembani kuchuluka, mwachitsanzo: 5" if lang == "ch" else "Please type quantity, example: 5"
        qty_avail = int("".join(nums)); idx = d["product_idx"]
        PRODUCTS[idx]["qty_avail"] = qty_avail; d["qty_avail"] = qty_avail
        sessions[to] = {"stage": "s_fee", "data": d}
        return f"Zikomo! {d['product']} - {d.get('price','')} - Matumba {qty_avail}\n\nMusanayambe kugulitsa, Mukuyenera kulipira ndalama yolembetsela yokwana MKW {SELLER_FEE:,} kudzera pa Airtel Money.\n\n1 Ndinalipira kale (I have paid)\n2 Sindinalipire (Not yet)" if lang == "ch" else f"Thanks! {d['product']} - {d.get('price','')} - {qty_avail} bags available\n\nBefore approval as a Seller, you need to pay a subscription fee of MKW {SELLER_FEE:,} via Airtel Money.\n\n1 I have paid\n2 Not yet"
    if stage == "s_fee":
        if t != "1": return "Chonde lipirani MKW 2,500 pa Airtel Money, kenako yankhani 1.\n\n1 Ndinalipira kale\n2 Sindinalipire" if lang == "ch" else "Please pay MKW 2,500 via Airtel Money first, then reply 1.\n\n1 I have paid\n2 Not yet"
        sessions[to] = {"stage": "s_fee_name", "data": d}
        return "Step 6: Dzina la munthu olipira (pa Airtel Money)?" if lang == "ch" else "Step 6: Name of the person who paid (on Airtel Money)?"
    if stage == "s_fee_name":
        d["fee_payer"] = text.strip(); sessions[to] = {"stage": "s_fee_confirm", "data": d}
        return "Step 7: Nambala ya Airtel Money yomwe munalipira?" if lang == "ch" else "Step 7: Airtel Money number you paid from?"
    if stage == "s_fee_confirm":
        digits = re.sub(r"\D", "", text or "")
        if len(digits) < 9 or len(digits) > 12: return "Nambala ya Airtel Money si yolondola. Lembani nambala yonse, mwachitsanzo: 0991234567" if lang == "ch" else "Invalid Airtel Money number. Type full number, example: 0991234567"
        d["fee_number"] = digits; d["phone"] = d.get("phone", to)
        registered[to] = {"role": "seller", "data": d.copy()}; save_to_sheet({"type": "seller", **d})
        alert_owner(f"🔔 NEW SELLER PAID MKW {SELLER_FEE} ✅\nName: {d.get('first_name','')} {d.get('surname','')}\nBusiness: {d.get('business','')}\nPhone: {d.get('phone', to)}\nArea: {d.get('village','')}\nProduct: {d.get('product','')} - {d.get('price','')} - Qty: {d.get('qty_avail','')}\nAirtel: {d.get('fee_payer','')} - {digits}\nProfile: {profile_link(to)}")
        sessions[to] = {"stage": "repeat", "data": d}
        return f"Zikomo {d['first_name']}, mwalembetsedwa ngati Ogulitsa✅\n\n{profile_text(to, {'role':'seller','data':d}, lang)}\n\n{repeat_menu(lang)}"
    if stage == "b_qty":
        d["qty"] = text.strip(); sessions[to] = {"stage": "b_soon", "data": d}; return W["soon"]
    if stage == "b_soon":
        d["how_soon"] = {"1": "Today/Lero", "2": "This Week/Sabata ino", "3": "This Month/Mwezi uno", "4": "Just Browsing"}.get(t, text.strip())
        sessions[to] = {"stage": "b_pay", "data": d}; return W["pay"]
    if stage == "b_pay":
        d["payment"] = {"1": "Airtel Money", "2": "TNM Mpamba"}.get(t, text.strip()); d["phone"] = d.get("phone", to)
        total, qty_num = total_price(d["product_idx"], d["qty"]); d["total"] = f"MKW {total:,}"; d["qty_num"] = qty_num
        registered[to] = {"role": "buyer", "data": d.copy()}; save_to_sheet({"type": "buyer", **d})
        alert_owner(f"🔔 New Buyer Signup:\n{d.get('first_name','')} {d.get('surname','')}\nPhone: {d.get('phone', to)}\nVillage: {d.get('village','')}\nWants: {d.get('product','')} x{d.get('qty','')} = {d['total']}\nProfile: {profile_link(to)}")
        sessions[to] = {"stage": "o_confirm", "data": d}
        return f"Zikomo {d['first_name']}, mwalembetsedwa ✅\n{d['product']} x{d['qty']}\nTotal: MKW {total:,}\n\n{profile_text(to, {'role':'buyer','data':d}, lang)}\n\nYankhani EYA kuti mupangenso order, kapena 2 Ngati Mwamaliza!" if lang == "ch" else f"Thanks {d['first_name']}, you're registered ✅\n\n{d['product']} x{d['qty']}\nTotal: MKW {total:,}\n\n{profile_text(to, {'role':'buyer','data':d}, lang)}\n\nReply EYA/YES to ORDER now, or 2 to end"
    if stage == "o_confirm":
        if t in ["yes", "eya"]:
            sessions[to] = {"stage": "ask_location", "data": d}; return "Tumizani komwe Mukukhala" if lang == "ch" else "Order started! Send your LOCATION (or share location pin)."
        if t == "2":
            sessions.pop(to, None); return "Zikomo kwambiri! Mukhale ndi Tsiku bwino 👋" if lang == "ch" else "Zikomo! Session ended. Reply HI to start again 👋"
        sessions.pop(to, None); return product_list()
    if stage == "ask_location":
        p = PRODUCTS[d["product_idx"]]
        extra = f"Qty: {d.get('qty','')} | Total: {d.get('total','')} | How soon: {d.get('how_soon','')} | Payment: {d.get('payment','')} | Buyer: {d.get('first_name','')} {d.get('surname','')}"
        save_to_sheet({"type": "order", "name": p["name"], "price": p["price"], "place": p["place"], "phone": d.get("phone", to), "location": text.strip(), "from": to, "extra": extra})
        alert_owner(f"🔔 New Order:\n{p['name']} - {p['price']}\nPhone: {d.get('phone', to)}\nLocation: {text.strip()}\nFrom: {to}\n{extra}")
        sessions[to] = {"stage": "repeat", "data": d}
        return f"Done! Order received ✅\n\n{p['name']} x{d.get('qty','')}\nTotal: {d.get('total','')}\nPhone: {d.get('phone', to)}\nLocation: {text.strip()}\n\nTikuyimbirani kuti Tilumikizane Zikomo!\n\n{repeat_menu(lang)}" if lang == "ch" else f"Done! Order received ✅\n\n{p['name']} x{d.get('qty','')}\nTotal: {d.get('total','')}\nPhone: {d.get('phone', to)}\nLocation: {text.strip()}\n\nWe will call you to confirm. Zikomo!\n\n{repeat_menu(lang)}"
    if stage == "repeat":
        if t == "1":
            sessions[to] = {"stage": "b_product", "data": d}; return "Kuti muguleso:\n\n" + product_list() + "\n\nYankhani nambala" if lang == "ch" else "Ordering again:\n\n" + product_list() + "\n\nReply with number"
        sessions.pop(to, None); return "Zikomo kwambiri! Mukhale ndi Tsiku bwino 👋" if lang == "ch" else "Zikomo! Session ended. Reply HI to start again 👋"
    sessions[to] = {"stage": "start"}; return "Reply HI / Moni to start"

def page(title, body):
    return f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{title}</title><style>body{{font-family:system-ui;background:#f6f7f9;margin:0;padding:16px}} .card{{background:#fff;max-width:640px;margin:12px auto;padding:20px;border-radius:16px;box-shadow:0 2px 10px #0001}} h1{{color:#137333}} .muted{{color:#666}} a{{color:#137333}} .wa{{display:block;background:#25D366;color:#fff!important;text-align:center;padding:16px;border-radius:12px;font-weight:bold;font-size:18px;text-decoration:none;margin:16px auto;max-width:640px}} </style></head><body>{body}<a class='wa' href='{WA_LINK}'>💬 Back to WhatsApp - Pitirizani Apa</a><p style='text-align:center' class='muted'>Tap above to order / register. Don't close WhatsApp.</p></body></html>"""

@app.route("/profile/<phone>")
def profile(phone):
    reg = check_registered(phone)
    if not reg:
        return page("Not found", "<div class='card'><h1>Profile not found</h1><p class='muted'>Register on WhatsApp first, then open your link.</p></div>"), 404
    d = reg["data"]; role = reg["role"].title()
    rows = "".join([f"<p><b>{k}:</b> {v}</p>" for k, v in d.items() if v not in ["", None] and k not in ["lang", "product_idx"]])
    return page(f"{d.get('first_name','')} - {SHOP_NAME}", f"<div class='card'><h1>{d.get('first_name','')} {d.get('surname','')}</h1><p><b>Role:</b> {role} ✅</p>{rows}<p><a href='/sellers'>View all sellers</a> | <a href='/buyers'>View all buyers</a></p></div>")

@app.route("/sellers")
def sellers():
    items = get_all_from_sheet("sellers")
    if not items:
        items = [{"data": v["data"], "phone": k} for k, v in registered.items() if v["role"] == "seller"]
    cards = "".join([f"<div class='card'><h3>{i.get('data',{}).get('first_name','')} {i.get('data',{}).get('surname','')}</h3><p>{i.get('data',{}).get('product','')} - {i.get('data',{}).get('price','')} - {i.get('data',{}).get('village','')}</p><a href='/profile/{i.get('phone','')}'>Open profile</a></div>" for i in items]) or "<div class='card'><p>No sellers yet.</p></div>"
    return page("Sellers", f"<div class='card'><h1>Sellers</h1></div>{cards}")

@app.route("/buyers")
def buyers():
    items = get_all_from_sheet("buyers")
    if not items:
        items = [{"data": v["data"], "phone": k} for k, v in registered.items() if v["role"] == "buyer"]
    cards = "".join([f"<div class='card'><h3>{i.get('data',{}).get('first_name','')} {i.get('data',{}).get('surname','')}</h3><p>{i.get('data',{}).get('product','')} - {i.get('data',{}).get('village','')}</p><a href='/profile/{i.get('phone','')}'>Open profile</a></div>" for i in items]) or "<div class='card'><p>No buyers yet.</p></div>"
    return page("Buyers", f"<div class='card'><h1>Buyers</h1></div>{cards}")

@app.route("/dashboard")
def dashboard():
    return page("Dashboard", f"<div class='card'><h1>{SHOP_NAME} Dashboard</h1><p><a href='/sellers'>Sellers</a> | <a href='/buyers'>Buyers</a></p><p class='muted'>Profiles auto-create on WhatsApp registration. Type PROFILE on WhatsApp to view inside chat.</p></div>")

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        if request.args.get("hub.verify_token") == VERIFY_TOKEN: return request.args.get("hub.challenge"), 200
        return "no", 403
    data = request.get_json(force=True, silent=True) or {}
    print(f"PAYLOAD: {data}", flush=True)
    try:
        value = data["entry"][0]["changes"][0]["value"]
        if "messages" not in value: return jsonify({"status": "ok"}), 200
        msg = value["messages"][0]; from_num = msg["from"]; text = msg.get("text", {}).get("body", "").strip()
        print(f"MSG from={from_num} text={text}", flush=True); send_message(from_num, handle(from_num, text))
    except Exception as e: print(f"WEBHOOK ERROR: {e}", flush=True)
    return jsonify({"status": "ok"}), 200

@app.route("/", methods=["GET"])
def home(): return "Tigulane Mbewu bot is running. Dashboard: /dashboard", 200

if __name__ == "__main__": app.run(host="0.0.0.0", port=int(os.getenv("PORT", 10000)))
