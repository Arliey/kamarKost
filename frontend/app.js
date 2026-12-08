// KamarKost - helper bersama. Komunikasi ke backend memakai HTTP (fetch).
const API_BASE = window.API_BASE || (location.port === '5000' ? '' : 'http://localhost:5000');
const rupiah = n => 'Rp ' + Number(n).toLocaleString('id-ID');
const session = {
  get token(){return localStorage.getItem('kk_token')},
  get user(){try{return JSON.parse(localStorage.getItem('kk_user'))}catch{return null}},
  set(t,u){localStorage.setItem('kk_token',t);localStorage.setItem('kk_user',JSON.stringify(u))},
  clear(){localStorage.removeItem('kk_token');localStorage.removeItem('kk_user')}
};
// Data contoh dipakai hanya bila backend tidak terjangkau (mis. front-end saja yang di-deploy di Vercel).
const DEMO_KOS = [
  {id:1, owner_id:2, pemilik:'Bu Slamet', nama:'Kos Slamet', alamat:'Jl. Telkom No. 10, Purwokerto', deskripsi:'Kos nyaman dekat kampus, lingkungan tenang.', harga:750000, tipe:'Putra', fasilitas:['WiFi','Kasur','Lemari','Kamar mandi dalam'], kamar_tersedia:5},
  {id:2, owner_id:2, pemilik:'Bu Slamet', nama:'Kos Melati', alamat:'Jl. Gerilya No. 22, Purwokerto', deskripsi:'Kos putri bersih dengan dapur bersama.', harga:900000, tipe:'Putri', fasilitas:['WiFi','AC','Dapur bersama'], kamar_tersedia:3}
];
function demoResponse(path){
  const [pth, qs] = path.split('?'); const p = new URLSearchParams(qs || '');
  let m = pth.match(/^\/kos\/(\d+)$/);
  if(m){ const k = DEMO_KOS.find(x => x.id === +m[1]); if(k) return k; }
  if(pth === '/kos'){
    const q = (p.get('q') || '').toLowerCase(), tipe = p.get('tipe'), max = +p.get('max_harga') || Infinity;
    return DEMO_KOS.filter(k => (!q || (k.nama + ' ' + k.alamat).toLowerCase().includes(q)) && (!tipe || k.tipe === tipe) && k.harga <= max);
  }
  return null;
}
async function api(path, method='GET', body){
  const headers = {'Content-Type':'application/json'};
  if(session.token) headers['Authorization'] = 'Bearer ' + session.token;
  let res;
  try{ res = await fetch(API_BASE + '/api' + path, {method, headers, body: body ? JSON.stringify(body) : undefined}); }
  catch(err){
    const demo = method === 'GET' ? demoResponse(path) : null;
    if(demo) return demo;
    throw new Error('Backend belum terhubung (front-end berjalan dalam mode demo).');
  }
  const data = await res.json().catch(()=>({}));
  if(!res.ok){
    if(res.status === 401 && session.token){ session.clear(); }
    throw new Error(data.error || 'Terjadi kesalahan');
  }
  return data;
}
function toast(msg){
  let t = document.getElementById('toast');
  if(!t){t = document.createElement('div'); t.id='toast'; document.body.appendChild(t);}
  t.textContent = msg; t.style.display='block'; clearTimeout(t._h);
  t._h = setTimeout(()=>t.style.display='none', 2800);
}
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function renderNav(){
  const u = session.user;
  document.getElementById('nav').innerHTML = `
    <div class="container"><a class="logo" href="index.html">Kamar<span>Kost</span></a>
    <nav><a href="index.html">Beranda</a><a href="index.html#cari">Cari Kos</a><a href="profil.html">Tim Kami</a>
    ${u ? `<a href="dashboard.html">${u.role==='owner'?'Dashboard':'Booking Saya'}</a><a href="#" id="logout">Keluar (${esc(u.nama.split(' ')[0])})</a>`
        : `<a class="btn sm" href="auth.html">Login / Daftar</a>`}</nav></div>`;
  const lo = document.getElementById('logout');
  if(lo) lo.onclick = e => {e.preventDefault(); session.clear(); location.href='index.html';};
}
function kosCard(k){
  return `<div class="card"><div class="photo">Foto kos</div><div class="body">
    <h3>${esc(k.nama)}</h3><div class="muted">${esc(k.alamat)}</div>
    <p><span class="badge">${esc(k.tipe)}</span> <span class="badge ${k.kamar_tersedia?'':'bad'}">${k.kamar_tersedia?k.kamar_tersedia+' kamar tersedia':'Penuh'}</span></p>
    <div class="row" style="align-items:center"><div class="price">${rupiah(k.harga)}<span class="muted" style="font-weight:400">/bulan</span></div>
    <a class="btn sm" style="flex:0" href="kos.html?id=${k.id}">Lihat Detail</a></div></div></div>`;
}
document.addEventListener('DOMContentLoaded', () => { if(document.getElementById('nav')) renderNav(); });
