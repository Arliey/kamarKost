import os, shutil, tempfile, json, sys
sys.path.insert(0, "backend")
tmp = tempfile.mktemp(suffix=".json"); shutil.copy("backend/data.json", tmp)
os.environ["KAMARKOST_DATA"] = tmp
import app as A
c = A.app.test_client()
def js(r): return r.get_json()
H = lambda t: {"Authorization": "Bearer " + t}
u = js(c.post("/api/login", json={"email": "andi@email.com", "password": "andi123"}))["token"]
o = js(c.post("/api/login", json={"email": "slamet@email.com", "password": "slamet123"}))["token"]
assert c.post("/api/login", json={"email": "x", "password": "y"}).status_code == 401
r = c.post("/api/register", json={"nama": "Budi", "email": "budi@email.com", "password": "budi123"}); assert r.status_code == 201
assert c.post("/api/register", json={"nama": "Budi", "email": "budi@email.com", "password": "budi123"}).status_code == 409
assert len(js(c.get("/api/kos"))) == 2
assert len(js(c.get("/api/kos?tipe=Putri"))) == 1 and len(js(c.get("/api/kos?max_harga=800000"))) == 1
assert len(js(c.get("/api/kos?q=melati"))) == 1
r = c.post("/api/kos", headers=H(o), json={"nama": "Kos Baru", "alamat": "X", "harga": 500000}); assert r.status_code == 201; kid = js(r)["id"]
assert c.post("/api/kos", headers=H(u), json={"nama": "a", "alamat": "b", "harga": 1}).status_code == 403
assert c.put(f"/api/kos/{kid}", headers=H(o), json={"harga": 600000}).status_code == 200
r = c.post("/api/bookings", headers=H(u), json={"kos_id": kid, "tanggal_sewa": "2026-12-20", "durasi": 3}); assert r.status_code == 201
b = js(r); assert b["total"] == 1800000
assert js(c.get(f"/api/kos/{kid}"))["kamar_tersedia"] == 0
assert c.post("/api/bookings", headers=H(u), json={"kos_id": kid, "tanggal_sewa": "2026-12-20", "durasi": 3}).status_code == 409
r = c.post("/api/payments", headers=H(u), json={"booking_id": b["id"], "metode_pembayaran": "QRIS"}); assert r.status_code == 201; p = js(r)
assert c.put(f"/api/payments/{p['id']}", headers=H(o), json={"status_pembayaran": "lunas"}).status_code == 200
assert c.put(f"/api/bookings/{b['id']}", headers=H(o), json={"status": "dikonfirmasi"}).status_code == 200
assert c.delete(f"/api/bookings/{b['id']}", headers=H(u)).status_code == 409
r = c.post("/api/chats", headers=H(u), json={"kos_id": kid, "pesan": "Halo"}); assert r.status_code == 201; cid = js(r)["id"]
assert len(js(c.get("/api/chats", headers=H(o)))) == 2
assert c.put(f"/api/chats/{cid}", headers=H(o)).status_code == 200
assert c.delete(f"/api/chats/{cid}", headers=H(u)).status_code == 200
assert c.put("/api/users/me", headers=H(u), json={"nama": "Andi P"}).status_code == 200
assert c.delete(f"/api/kos/{kid}", headers=H(o)).status_code == 200
assert c.get("/api/bookings").status_code == 401
print("SEMUA TES LULUS")
