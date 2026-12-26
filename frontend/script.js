const $ = s => document.querySelector(s);
const md = t => {
  const clean = String(t ?? "").replace(/【[^】]*】/g, "");
  if (!window.marked || !window.DOMPurify) return esc(clean);
  return DOMPurify.sanitize(marked.parse(clean, { breaks: true }));
};
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let sites = [], chats = JSON.parse(sessionStorage.getItem("chats") || "[]"), cur = null;

async function api(path, opt = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opt });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.detail || "Request failed");
  return d;
}
const save = () => sessionStorage.setItem("chats", JSON.stringify(chats));
const chat = () => chats.find(c => c.id === cur);

async function loadSites() { sites = await api("/websites"); renderSites(); }
function renderSites() {
  $("#siteList").innerHTML = sites.map(s => `<div class="item"><span title="${esc(s.url)}">${esc(s.title)}</span>
    <button data-sum="${s.id}" title="Summarize">📝</button><button data-del="${s.id}" title="Remove">✕</button></div>`).join("") || '<small style="color:var(--muted)">None yet</small>';
  $("#recent").innerHTML = sites.slice(0, 6).map(s => `<div class="glass card"><b>${esc(s.title)}</b><small>${esc(s.url)}</small><br><small>${s.words} words · ${s.chunks} chunks</small></div>`).join("");
}
$("#siteList").onclick = async e => {
  if (e.target.dataset.del) { await api("/website/" + e.target.dataset.del, { method: "DELETE" }); loadSites(); }
  if (e.target.dataset.sum) summarize([e.target.dataset.sum]);
};

async function addSite() {
  const url = $("#urlInput").value.trim(), st = $("#status");
  if (!url) return;
  $("#addBtn").disabled = true;
  st.className = ""; st.innerHTML = 'Fetching, extracting and embedding… <div class="bar"><i></i></div>';
  try {
    const w = await api("/add-website", { method: "POST", body: JSON.stringify({ url }) });
    st.className = "ok"; st.textContent = `✓ Added “${w.title}” (${w.chunks} chunks)`; $("#urlInput").value = "";
    await loadSites();
  } catch (e) { st.className = "err"; st.textContent = e.message; }
  $("#addBtn").disabled = false;
}

function newChat() { cur = Date.now(); chats.unshift({ id: cur, title: "New chat", messages: [] }); save(); renderChats(); renderMsgs(); }
function renderChats() {
  $("#chatList").innerHTML = chats.map(c => `<div class="item ${c.id === cur ? "on" : ""}" data-id="${c.id}"><span>${esc(c.title)}</span></div>`).join("");
}
$("#chatList").onclick = e => { const it = e.target.closest(".item"); if (it) { cur = +it.dataset.id; renderChats(); renderMsgs(); } };

function msgHTML(m, i) {
  if (m.role === "user") return `<div class="msg user">${esc(m.content)}</div>`;
  const src = (m.sources || []).map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">🔗 ${esc(s.title)}</a>`).join("");
  return `<div class="msg ai">${md(m.content)}${src ? `<div class="src">Sources: ${src}</div>` : ""}<button class="copy" data-copy="${i}">📋 Copy answer</button></div>`;
}
function renderMsgs() {
  const c = chat(), box = $("#messages");
  box.querySelectorAll(".msg").forEach(n => n.remove());
  $("#home").style.display = c && c.messages.length ? "none" : "";
  (c ? c.messages : []).forEach((m, i) => box.insertAdjacentHTML("beforeend", msgHTML(m, i)));
  box.scrollTop = box.scrollHeight;
}
$("#messages").onclick = e => {
  if (e.target.dataset.copy) { navigator.clipboard.writeText(chat().messages[+e.target.dataset.copy].content); e.target.textContent = "✓ Copied"; }
};

async function send() {
  const q = $("#q").value.trim();
  if (!q) return;
  if (!sites.length) { $("#status").className = "err"; $("#status").textContent = "Add a website first."; return; }
  if (!chat()) newChat();
  const c = chat(), history = c.messages.slice(-6).map(m => ({ role: m.role, content: m.content }));
  if (!c.messages.length) c.title = q.slice(0, 40);
  c.messages.push({ role: "user", content: q }); $("#q").value = ""; renderChats(); renderMsgs();
  $("#messages").insertAdjacentHTML("beforeend", '<div class="msg ai" id="typing"><div class="dots"><span></span><span></span><span></span></div></div>');
  $("#messages").scrollTop = 1e9;
  try {
    const r = await api("/chat", { method: "POST", body: JSON.stringify({ question: q, history }) });
    c.messages.push({ role: "assistant", content: r.answer, sources: r.sources });
  } catch (e) { c.messages.push({ role: "assistant", content: "⚠️ " + e.message }); }
  save(); renderMsgs();
}

async function summarize(ids) {
  $("#modal").hidden = false; $("#modalBody").innerHTML = '<div class="dots"><span></span><span></span><span></span></div> Generating summary…';
  try {
    const s = await api("/summarize", { method: "POST", body: JSON.stringify({ website_ids: ids }) });
    $("#modalBody").innerHTML = `<h2>${esc(s.title)}</h2><p>${esc(s.overview)}</p>
      <h4>Key points</h4><ul>${(s.key_points || []).map(p => `<li>${esc(p)}</li>`).join("")}</ul>
      <h4>Important topics</h4>${(s.topics || []).map(t => `<span class="tag">${esc(t)}</span>`).join("")}
      <h4>Important sections</h4>${(s.sections || []).map(x => `<p><b>${esc(x.heading)}</b><br>${esc(x.summary)}</p>`).join("")}
      <h4>Complete summary</h4><p>${esc(s.summary)}</p>`;
  } catch (e) { $("#modalBody").innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}

$("#addBtn").onclick = addSite;
$("#urlInput").onkeydown = e => { if (e.key === "Enter") addSite(); };
$("#send").onclick = send;
$("#q").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } };
$("#newChat").onclick = newChat;
$("#addNav").onclick = () => { const c = chat(); if (c) { c.messages = []; save(); renderMsgs(); } $("#urlInput").focus(); };
$("#clearBtn").onclick = () => { const c = chat(); if (c) { c.messages = []; c.title = "New chat"; save(); renderChats(); renderMsgs(); } };
$("#closeModal").onclick = () => ($("#modal").hidden = true);
$("#menuBtn").onclick = () => $("#sidebar").classList.toggle("open");
$("#themeBtn").onclick = () => {
  const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = t; localStorage.setItem("theme", t);
};
document.documentElement.dataset.theme = localStorage.getItem("theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
if (chats.length) cur = chats[0].id;
renderChats(); renderMsgs(); loadSites();
