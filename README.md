# KamarKost

Aplikasi web pencarian dan pemesanan kos (Tugas Komputasi Awan dan Terdistribusi, kelompok Rezeki Infinity, kelas 12-IF-03).

- **Front-end**: HTML, CSS, JavaScript statis (`frontend/`)
- **Back-end**: Python Flask REST API (`backend/`), data disimpan di `backend/data.json` (JSON/dictionary, tanpa database)
- **Komunikasi**: protokol HTTP, request/response JSON (`/api/...`), autentikasi token via header `Authorization: Bearer <token>`

## Menjalankan

```bash
# 1) Back-end (http://localhost:5000)
cd backend
pip install -r requirements.txt
python app.py

# 2) Front-end (terminal lain, http://localhost:8000)
cd frontend
python -m http.server 8000
```

## Deploy front-end ke Vercel

Import repositori ke Vercel, Framework Preset: **Other**, tanpa build command (`vercel.json` sudah mengarahkan output ke folder `frontend`). Tanpa back-end, halaman daftar kos memakai data contoh (mode demo); halaman `profil.html` memuat profil anggota kelompok.

Jika back-end berada di alamat lain (mis. server EC2), set sebelum memuat `app.js`:
`<script>window.API_BASE = 'http://IP-SERVER:5000'</script>`

Akun demo: `andi@email.com / andi123` (pencari kos), `slamet@email.com / slamet123` (pemilik kos).

## Uji otomatis API

```bash
pip install flask
python test_api.py
```

## Endpoint ringkas

| Endpoint | Keterangan |
|---|---|
| `POST /api/register`, `POST /api/login` | Registrasi dan login |
| `GET/PUT/DELETE /api/users/me` | Profil sendiri |
| `GET /api/kos?q=&tipe=&max_harga=`, `GET /api/kos/<id>` | Cari dan detail kos |
| `POST/PUT/DELETE /api/kos` | Kelola kos (pemilik) |
| `POST/GET/PUT/DELETE /api/bookings` | Pemesanan |
| `POST/GET/PUT/DELETE /api/payments` | Pembayaran |
| `POST/GET/PUT/DELETE /api/chats` | Chat pengguna dan pemilik |

Catatan: password disimpan apa adanya di JSON karena ini tugas kuliah tanpa database; jangan dipakai untuk produksi.
