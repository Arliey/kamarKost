"""KamarKost - backend Flask (tanpa database, data disimpan di data.json).

Komunikasi dengan frontend memakai protokol HTTP (REST API, format JSON).
Jalankan: python app.py  ->  http://localhost:5000
"""
import json
import os
import secrets
import threading
from functools import wraps

from flask import Flask, jsonify, request

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.environ.get("KAMARKOST_DATA", os.path.join(BASE, "data.json"))
LOCK = threading.Lock()
TOKENS = {}  # token -> user_id (in-memory)

app = Flask(__name__)


# ---------- penyimpanan JSON/dictionary ----------
def load():
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def save(db):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def next_id(table):
    return str(max([int(k) for k in table] or [0]) + 1)


def err(msg, code=400):
    return jsonify({"error": msg}), code


def public_user(uid, u):
    return {"id": int(uid), **{k: v for k, v in u.items() if k != "password"}}


def with_id(table):
    return [{"id": int(k), **v} for k, v in table.items()]


# ---------- CORS (frontend dan backend beda port) ----------
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return resp


@app.route("/api/<path:_>", methods=["OPTIONS"])
def preflight(_):
    return "", 204


# ---------- autentikasi sederhana (token) ----------
def auth(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            token = request.headers.get("Authorization", "").replace("Bearer ", "")
            uid = TOKENS.get(token)
            if not uid:
                return err("Silakan login terlebih dahulu", 401)
            db = load()
            user = db["users"].get(uid)
            if not user:
                return err("User tidak ditemukan", 401)
            if role and user["role"] != role:
                return err("Akses ditolak untuk role ini", 403)
            return fn(db, uid, user, *a, **kw)
        return wrapper
    return deco


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


# ---------- USER ----------
@app.post("/api/register")
def register():
    d = request.get_json(force=True, silent=True) or {}
    for f in ("nama", "email", "password"):
        if not d.get(f):
            return err(f"Field '{f}' wajib diisi")
    if len(d["password"]) < 6:
        return err("Password minimal 6 karakter")
    role = d.get("role", "user")
    if role not in ("user", "owner"):
        return err("Role tidak valid")
    with LOCK:
        db = load()
        if any(u["email"] == d["email"] for u in db["users"].values()):
            return err("Email sudah terdaftar", 409)
        uid = next_id(db["users"])
        db["users"][uid] = {"nama": d["nama"], "email": d["email"], "password": d["password"],
                            "nomor_telepon": d.get("nomor_telepon", ""), "role": role}
        save(db)
    return jsonify(public_user(uid, db["users"][uid])), 201


@app.post("/api/login")
def login():
    d = request.get_json(force=True, silent=True) or {}
    db = load()
    for uid, u in db["users"].items():
        if u["email"] == d.get("email") and u["password"] == d.get("password"):
            token = secrets.token_hex(16)
            TOKENS[token] = uid
            return jsonify({"token": token, "user": public_user(uid, u)})
    return err("Email atau password salah", 401)


@app.get("/api/users/me")
@auth()
def me(db, uid, user):
    return jsonify(public_user(uid, user))


@app.put("/api/users/me")
@auth()
def update_me(db, uid, user):
    d = request.get_json(force=True, silent=True) or {}
    with LOCK:
        db = load()
        for f in ("nama", "nomor_telepon", "password"):
            if d.get(f):
                db["users"][uid][f] = d[f]
        save(db)
    return jsonify(public_user(uid, db["users"][uid]))


@app.delete("/api/users/me")
@auth()
def delete_me(db, uid, user):
    with LOCK:
        db = load()
        del db["users"][uid]
        save(db)
    for t in [t for t, v in TOKENS.items() if v == uid]:
        del TOKENS[t]
    return jsonify({"message": "Akun dihapus"})


# ---------- KOS ----------
@app.get("/api/kos")
def list_kos():
    db = load()
    q = request.args.get("q", "").lower()
    tipe = request.args.get("tipe", "")
    max_harga = request.args.get("max_harga", type=int)
    out = []
    for k in with_id(db["kos"]):
        if q and q not in (k["nama"] + " " + k["alamat"]).lower():
            continue
        if tipe and k["tipe"] != tipe:
            continue
        if max_harga and k["harga"] > max_harga:
            continue
        k["pemilik"] = db["users"].get(str(k["owner_id"]), {}).get("nama", "-")
        out.append(k)
    return jsonify(out)


@app.get("/api/kos/<kid>")
def get_kos(kid):
    db = load()
    k = db["kos"].get(kid)
    if not k:
        return err("Kos tidak ditemukan", 404)
    return jsonify({"id": int(kid), **k, "pemilik": db["users"].get(str(k["owner_id"]), {}).get("nama", "-")})


@app.post("/api/kos")
@auth("owner")
def create_kos(db, uid, user):
    d = request.get_json(force=True, silent=True) or {}
    for f in ("nama", "alamat", "harga"):
        if not d.get(f):
            return err(f"Field '{f}' wajib diisi")
    with LOCK:
        db = load()
        kid = next_id(db["kos"])
        db["kos"][kid] = {"owner_id": int(uid), "nama": d["nama"], "alamat": d["alamat"],
                          "deskripsi": d.get("deskripsi", ""), "harga": int(d["harga"]),
                          "tipe": d.get("tipe", "Campur"), "fasilitas": d.get("fasilitas", []),
                          "kamar_tersedia": int(d.get("kamar_tersedia", 1))}
        save(db)
    return jsonify({"id": int(kid), **db["kos"][kid]}), 201


def own_kos(db, uid, kid):
    k = db["kos"].get(kid)
    if not k:
        return None, err("Kos tidak ditemukan", 404)
    if str(k["owner_id"]) != uid:
        return None, err("Bukan kos milik Anda", 403)
    return k, None


@app.put("/api/kos/<kid>")
@auth("owner")
def update_kos(db, uid, user, kid):
    k, e = own_kos(db, uid, kid)
    if e:
        return e
    d = request.get_json(force=True, silent=True) or {}
    with LOCK:
        db = load()
        for f in ("nama", "alamat", "deskripsi", "harga", "tipe", "fasilitas", "kamar_tersedia"):
            if f in d:
                db["kos"][kid][f] = int(d[f]) if f in ("harga", "kamar_tersedia") else d[f]
        save(db)
    return jsonify({"id": int(kid), **db["kos"][kid]})


@app.delete("/api/kos/<kid>")
@auth("owner")
def delete_kos(db, uid, user, kid):
    k, e = own_kos(db, uid, kid)
    if e:
        return e
    with LOCK:
        db = load()
        del db["kos"][kid]
        save(db)
    return jsonify({"message": "Kos dihapus"})


# ---------- BOOKING (User + Kos + Booking) ----------
@app.post("/api/bookings")
@auth("user")
def create_booking(db, uid, user):
    d = request.get_json(force=True, silent=True) or {}
    kid = str(d.get("kos_id", ""))
    durasi = int(d.get("durasi", 0) or 0)
    if not d.get("tanggal_sewa") or durasi < 1:
        return err("tanggal_sewa dan durasi (bulan) wajib diisi")
    with LOCK:
        db = load()
        k = db["kos"].get(kid)
        if not k:
            return err("Kos tidak ditemukan", 404)
        if k["kamar_tersedia"] < 1:
            return err("Kamar penuh", 409)
        k["kamar_tersedia"] -= 1
        bid = next_id(db["bookings"])
        db["bookings"][bid] = {"user_id": int(uid), "kos_id": int(kid), "tanggal_sewa": d["tanggal_sewa"],
                               "durasi": durasi, "total": k["harga"] * durasi, "status": "menunggu"}
        save(db)
    return jsonify({"id": int(bid), **db["bookings"][bid]}), 201


@app.get("/api/bookings")
@auth()
def list_bookings(db, uid, user):
    out = []
    for b in with_id(db["bookings"]):
        k = db["kos"].get(str(b["kos_id"]), {})
        mine = str(b["user_id"]) == uid
        owned = user["role"] == "owner" and str(k.get("owner_id")) == uid
        if mine or owned:
            b["kos_nama"] = k.get("nama", "(dihapus)")
            b["penyewa"] = db["users"].get(str(b["user_id"]), {}).get("nama", "-")
            out.append(b)
    return jsonify(out)


@app.put("/api/bookings/<bid>")
@auth("owner")
def update_booking(db, uid, user, bid):
    b = db["bookings"].get(bid)
    if not b:
        return err("Booking tidak ditemukan", 404)
    if str(db["kos"].get(str(b["kos_id"]), {}).get("owner_id")) != uid:
        return err("Bukan booking untuk kos Anda", 403)
    status = (request.get_json(force=True, silent=True) or {}).get("status")
    if status not in ("menunggu", "dikonfirmasi", "ditolak", "selesai"):
        return err("Status tidak valid")
    with LOCK:
        db = load()
        db["bookings"][bid]["status"] = status
        save(db)
    return jsonify({"id": int(bid), **db["bookings"][bid]})


@app.delete("/api/bookings/<bid>")
@auth("user")
def cancel_booking(db, uid, user, bid):
    b = db["bookings"].get(bid)
    if not b or str(b["user_id"]) != uid:
        return err("Booking tidak ditemukan", 404)
    if b["status"] not in ("menunggu",):
        return err("Hanya booking berstatus 'menunggu' yang bisa dibatalkan", 409)
    with LOCK:
        db = load()
        if str(b["kos_id"]) in db["kos"]:
            db["kos"][str(b["kos_id"])]["kamar_tersedia"] += 1
        db["payments"] = {k: v for k, v in db["payments"].items() if str(v["booking_id"]) != bid}
        del db["bookings"][bid]
        save(db)
    return jsonify({"message": "Booking dibatalkan"})


# ---------- PEMBAYARAN (User + Booking + Pembayaran) ----------
@app.post("/api/payments")
@auth("user")
def create_payment(db, uid, user):
    d = request.get_json(force=True, silent=True) or {}
    bid = str(d.get("booking_id", ""))
    b = db["bookings"].get(bid)
    if not b or str(b["user_id"]) != uid:
        return err("Booking tidak ditemukan", 404)
    if any(str(p["booking_id"]) == bid for p in db["payments"].values()):
        return err("Pembayaran untuk booking ini sudah ada", 409)
    with LOCK:
        db = load()
        pid = next_id(db["payments"])
        db["payments"][pid] = {"booking_id": int(bid), "user_id": int(uid),
                               "metode_pembayaran": d.get("metode_pembayaran", "Transfer"),
                               "status_pembayaran": "menunggu verifikasi"}
        save(db)
    return jsonify({"id": int(pid), **db["payments"][pid]}), 201


@app.get("/api/payments")
@auth()
def list_payments(db, uid, user):
    out = []
    for p in with_id(db["payments"]):
        b = db["bookings"].get(str(p["booking_id"]), {})
        k = db["kos"].get(str(b.get("kos_id")), {})
        if str(p["user_id"]) == uid or (user["role"] == "owner" and str(k.get("owner_id")) == uid):
            p["total"] = b.get("total")
            out.append(p)
    return jsonify(out)


@app.put("/api/payments/<pid>")
@auth("owner")
def update_payment(db, uid, user, pid):
    p = db["payments"].get(pid)
    if not p:
        return err("Pembayaran tidak ditemukan", 404)
    b = db["bookings"].get(str(p["booking_id"]), {})
    if str(db["kos"].get(str(b.get("kos_id")), {}).get("owner_id")) != uid:
        return err("Bukan pembayaran untuk kos Anda", 403)
    status = (request.get_json(force=True, silent=True) or {}).get("status_pembayaran")
    if status not in ("belum dibayar", "menunggu verifikasi", "lunas", "ditolak"):
        return err("Status tidak valid")
    with LOCK:
        db = load()
        db["payments"][pid]["status_pembayaran"] = status
        save(db)
    return jsonify({"id": int(pid), **db["payments"][pid]})


@app.delete("/api/payments/<pid>")
@auth("user")
def delete_payment(db, uid, user, pid):
    p = db["payments"].get(pid)
    if not p or str(p["user_id"]) != uid:
        return err("Pembayaran tidak ditemukan", 404)
    if p["status_pembayaran"] == "lunas":
        return err("Pembayaran lunas tidak dapat dihapus", 409)
    with LOCK:
        db = load()
        del db["payments"][pid]
        save(db)
    return jsonify({"message": "Pembayaran dihapus"})


# ---------- CHAT (User + Kos + Chat) ----------
@app.post("/api/chats")
@auth()
def send_chat(db, uid, user):
    d = request.get_json(force=True, silent=True) or {}
    kid = str(d.get("kos_id", ""))
    if kid not in db["kos"] or not d.get("pesan"):
        return err("kos_id valid dan pesan wajib diisi")
    owner = db["kos"][kid]["owner_id"]
    receiver = d.get("receiver_id") if user["role"] == "owner" else owner
    if not receiver or str(receiver) not in db["users"]:
        return err("receiver_id tidak valid")
    with LOCK:
        db = load()
        cid = next_id(db["chats"])
        db["chats"][cid] = {"sender_id": int(uid), "receiver_id": int(receiver), "kos_id": int(kid),
                            "pesan": d["pesan"], "dibaca": False}
        save(db)
    return jsonify({"id": int(cid), **db["chats"][cid]}), 201


@app.get("/api/chats")
@auth()
def list_chats(db, uid, user):
    kid = request.args.get("kos_id")
    out = []
    for c in with_id(db["chats"]):
        if int(uid) not in (c["sender_id"], c["receiver_id"]):
            continue
        if kid and str(c["kos_id"]) != kid:
            continue
        c["pengirim"] = db["users"].get(str(c["sender_id"]), {}).get("nama", "-")
        c["kos_nama"] = db["kos"].get(str(c["kos_id"]), {}).get("nama", "-")
        out.append(c)
    return jsonify(out)


@app.put("/api/chats/<cid>")
@auth()
def read_chat(db, uid, user, cid):
    c = db["chats"].get(cid)
    if not c or str(c["receiver_id"]) != uid:
        return err("Pesan tidak ditemukan", 404)
    with LOCK:
        db = load()
        db["chats"][cid]["dibaca"] = True
        save(db)
    return jsonify({"id": int(cid), **db["chats"][cid]})


@app.delete("/api/chats/<cid>")
@auth()
def delete_chat(db, uid, user, cid):
    c = db["chats"].get(cid)
    if not c or str(c["sender_id"]) != uid:
        return err("Pesan tidak ditemukan", 404)
    with LOCK:
        db = load()
        del db["chats"][cid]
        save(db)
    return jsonify({"message": "Pesan dihapus"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
