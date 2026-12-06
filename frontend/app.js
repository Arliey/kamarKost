// KamarKost - helper bersama. Komunikasi ke backend memakai HTTP (fetch).
const API_BASE = window.API_BASE || (location.port === '5000' ? '' : 'http://localhost:5000');
const rupiah = n => 'Rp ' + Number(n).toLocaleString('id-ID');
const session = {
  get token(){return localStorage.getItem('kk_token')},
  get user(){try{return JSON.parse(localStorage.getItem('kk_user'))}catch{return null}},
  set(t,u){localStorage.setItem('kk_token',t);localStorage.setItem('kk_user',JSON.stringify(u))},
  clear(){localStorage.removeItem('kk_token');localStorage.removeItem('kk_user')}
};
async function api(path, method='GET', body){
  const headers = {'Content-Type':'application/json'};
  if(session.token) headers['Authorization'] = 'Bearer ' + session.token;
  const res = await fetch(API_BASE + '/api' + path, {method, headers, body: body ? JSON.stringify(body) : undefined});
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
    <nav><a href="index.html">Beranda</a><a href="index.html#cari">Cari Kos</a>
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
