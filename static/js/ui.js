// Shared UI helpers, icons and illustrations.

export const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

// ------------------------------------------------------------------ icons (24px stroke icons)
const P = {
  home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/>',
  calendar: '<rect x="3" y="4.5" width="18" height="17" rx="3"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/><path d="M8 14h.01M12 14h.01M16 14h.01M8 17.5h.01M12 17.5h.01"/>',
  calplus: '<rect x="3" y="4.5" width="18" height="17" rx="3"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4M12 12.5v6M9 15.5h6"/>',
  help: '<circle cx="12" cy="12" r="9.5"/><path d="M9.3 9.2a2.8 2.8 0 0 1 5.4 1c0 1.9-2.7 2.4-2.7 4"/><path d="M12 17.6h.01"/>',
  heart: '<path d="M12 20.5s-7.5-4.4-7.5-10a4.3 4.3 0 0 1 7.5-2.9 4.3 4.3 0 0 1 7.5 2.9c0 5.6-7.5 10-7.5 10Z"/>',
  sparkle: '<path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7Z"/>',
  right: '<path d="m9 5 7 7-7 7"/>',
  left: '<path d="m15 5-7 7 7 7"/>',
  down: '<path d="m5 9 7 7 7-7"/>',
  arrow: '<path d="M4 12h16M14 6l6 6-6 6"/>',
  phone: '<path d="M5 3.5h3.2l1.6 4.2-2.1 1.4a11 11 0 0 0 5.2 5.2l1.4-2.1 4.2 1.6V17a2.5 2.5 0 0 1-2.7 2.5A15.5 15.5 0 0 1 2.5 6.2 2.5 2.5 0 0 1 5 3.5Z"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5"/>',
  pin: '<path d="M12 21s-6.5-5.8-6.5-11a6.5 6.5 0 0 1 13 0c0 5.2-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/>',
  clock: '<circle cx="12" cy="12" r="9.5"/><path d="M12 7v5l3.2 2"/>',
  book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5v-15Z"/><path d="M4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5"/>',
  wind: '<path d="M3 8h11a3 3 0 1 0-3-3"/><path d="M3 12h16a3 3 0 1 1-3 3"/><path d="M3 16h7"/>',
  chart: '<path d="M3 3v18h18"/><path d="m7 15 4-5 3 3 5-6"/>',
  smile: '<circle cx="12" cy="12" r="9.5"/><path d="M8 14.5s1.5 2 4 2 4-2 4-2"/><path d="M9 9.5h.01M15 9.5h.01"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14a6.5 6.5 0 0 1 3.5 6"/>',
  logout: '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3"/><path d="M10 17l-5-5 5-5M5 12h11"/>',
  info: '<circle cx="12" cy="12" r="9.5"/><path d="M12 11v6M12 7.5h.01"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  play: '<path d="M7 4.5v15l13-7.5-13-7.5Z" fill="currentColor"/>',
  pause: '<path d="M7 4.5h3.5v15H7zM13.5 4.5H17v15h-3.5z" fill="currentColor"/>',
  bell: '<path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9Z"/><path d="M10 20a2.2 2.2 0 0 0 4 0"/>',
  bulb: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z"/>',
  shield: '<path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.4 7.5 9.5 4.3-1.1 7.5-4.9 7.5-9.5V6L12 3Z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
  trash: '<path d="M4 7h16M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  clipboard: '<rect x="5" y="4" width="14" height="18" rx="2.5"/><path d="M9 2.5h6v3H9zM8.5 11h7M8.5 15h5"/>',
  lifebuoy: '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="4"/><path d="m5.3 5.3 3.9 3.9M14.8 14.8l3.9 3.9M18.7 5.3l-3.9 3.9M9.2 14.8l-3.9 3.9"/>',
  message: '<path d="M4 5h16v11H9l-5 4V5Z"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M4 16V5a1 1 0 0 1 1-1h11"/>',
  leaf: '<path d="M5 19c0-8 5-13 15-14-1 10-6 15-14 15"/><path d="M5 19 13 11"/>',
  moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z"/>',
  coffee: '<path d="M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9Z"/><path d="M17 10h1.5a2.5 2.5 0 0 1 0 5H17M8 3v3M12 3v3"/>',
};
export const icon = (name, cls = "") =>
  `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[name] || ""}</svg>`;

// ------------------------------------------------------------------ characters
const CHAR = {
  scared:   { hair: "#e8675f", skin: "#f7d6c4", top: "#fbe1e6", collar: "#e8675f", style: "long", bow: true },
  angry:    { hair: "#2f9e5b", skin: "#f2cdb6", top: "#2f2544", collar: "#fff", style: "bob" },
  happy:    { hair: "#f5c12e", skin: "#9c5d3d", top: "#f5c12e", collar: "#f8d55c", style: "curly" },
  excited:  { hair: "#8cc6ea", skin: "#7a4a31", top: "#79b0d6", collar: "#fff", style: "buns", stripes: true },
  confused: { hair: "#f3cd37", skin: "#f7d6c4", top: "#f3cd37", collar: "#2f2544", style: "short" },
  sad:      { hair: "#8a6fd1", skin: "#f2cdb6", top: "#8a6fd1", collar: "#fff", style: "bob" },
  calm:     { hair: "#2c2236", skin: "#f2cdb6", top: "#c4aef0", collar: "#fff", style: "long" },
};

function hairBack(c) {
  switch (c.style) {
    case "long": return `<path d="M22 52c0-22 12-34 28-34s28 12 28 34v34H22Z" fill="${c.hair}"/>`;
    case "bob": return `<path d="M23 54c0-22 11-33 27-33s27 11 27 33c0 8-2 14-4 18H27c-2-4-4-10-4-18Z" fill="${c.hair}"/>`;
    case "curly": {
      let s = "";
      [[28, 34], [38, 24], [50, 20], [62, 24], [72, 34], [76, 48], [74, 62], [26, 62], [24, 48], [30, 70], [70, 70]]
        .forEach(([x, y]) => (s += `<circle cx="${x}" cy="${y}" r="11" fill="${c.hair}"/>`));
      return s;
    }
    case "buns": return `<circle cx="27" cy="34" r="10" fill="${c.hair}"/><circle cx="73" cy="34" r="10" fill="${c.hair}"/><circle cx="22" cy="60" r="7" fill="${c.hair}"/><circle cx="78" cy="60" r="7" fill="${c.hair}"/>`;
    default: return "";
  }
}
function hairFront(c) {
  if (c.style === "short") {
    return `<path d="M25 48c-1-16 10-27 25-27s27 9 25 27c-4-6-9-9-13-10l-2 6-5-7-5 7-4-7-4 6c-6 1-11 4-17 5Z" fill="${c.hair}"/>`;
  }
  if (c.style === "curly") return `<path d="M27 45c2-15 12-22 23-22s21 7 23 22c-7-7-15-9-23-9s-16 2-23 9Z" fill="${c.hair}"/>`;
  return `<path d="M26 47c0-16 10-25 24-25s24 9 24 25c-6-6-12-10-19-10-3 0-6 4-9 4-7 0-14 2-20 6Z" fill="${c.hair}"/>`;
}
function expression(id) {
  const ink = "#2f2544";
  const blush = `<ellipse cx="38" cy="58" rx="4" ry="2.4" fill="#f29b9b" opacity=".7"/><ellipse cx="62" cy="58" rx="4" ry="2.4" fill="#f29b9b" opacity=".7"/>`;
  const S = `stroke="${ink}" stroke-width="2.2" fill="none" stroke-linecap="round"`;
  switch (id) {
    case "scared": return `${blush}<path d="M36 45l7-3M64 45l-7-3" ${S}/><circle cx="41" cy="51" r="2.6" fill="${ink}"/><circle cx="59" cy="51" r="2.6" fill="${ink}"/><path d="M43 63q2.3-2 4.6 0t4.6 0 4.6 0" ${S}/><path d="M71 40q3 4 0 6-3-2 0-6Z" fill="#9fd3f0"/>`;
    case "angry": return `<path d="M35 43l9 4M65 43l-9 4" ${S}/><path d="M38 51h7M55 51h7" ${S}/><path d="M43 64q7-5 14 0" ${S}/><ellipse cx="50" cy="57" rx="2.4" ry="1.8" fill="#6aa56f"/>`;
    case "happy": return `${blush}<path d="M37 51q4-4 8 0M55 51q4-4 8 0" ${S}/><path d="M42 59q8 7 16 0" ${S}/>`;
    case "excited": return `${blush}<path d="M37 50q4-4 8 0M55 50q4-4 8 0" ${S}/><path d="M42 58h16q-1 8-8 8t-8-8Z" fill="${ink}"/><path d="M45 62q5 3 10 0" stroke="#f08f8f" stroke-width="2" fill="none"/>`;
    case "confused": return `<path d="M36 43q4-3 8 0M57 41l7 2" ${S}/><circle cx="41" cy="50" r="2.8" fill="${ink}"/><circle cx="60" cy="50" r="2.2" fill="${ink}"/><ellipse cx="50" cy="62" rx="3.6" ry="4.6" fill="${ink}"/>`;
    case "sad": return `${blush}<path d="M36 46l7 2M64 46l-7 2" ${S}/><path d="M37 52q4 3 8 0M55 52q4 3 8 0" ${S}/><path d="M43 64q7-5 14 0" ${S}/><path d="M38 57q-2 4 0 6 2-2 0-6Z" fill="#9fd3f0"/>`;
    default: return `${blush}<path d="M37 51q4-3 8 0M55 51q4-3 8 0" ${S}/><path d="M44 59q6 5 12 0" ${S}/>`;
  }
}
export function character(id, { label = "" } = {}) {
  const c = CHAR[id] || CHAR.calm;
  const stripes = c.stripes ? `<path d="M22 98h56M20 104h60" stroke="#fff" stroke-width="2.5" opacity=".8"/>` : "";
  const bow = c.bow ? `<path d="M36 24l8 5-8 5Zm16 0-8 5 8 5Z" fill="${ink2}"/><circle cx="44" cy="29" r="2.5" fill="${ink2}"/>` : "";
  return `<svg viewBox="0 0 100 110" role="img" aria-label="${esc(label || id)}">
    ${hairBack(c)}
    <path d="M14 110c0-18 15-28 36-28s36 10 36 28Z" fill="${c.top}"/>${stripes}
    <path d="M42 82h16l-8 8Z" fill="${c.collar}"/>
    <rect x="44" y="70" width="12" height="13" rx="4" fill="${c.skin}"/>
    <circle cx="50" cy="50" r="24" fill="${c.skin}"/>
    <ellipse cx="25.5" cy="53" rx="3.5" ry="5" fill="${c.skin}"/><ellipse cx="74.5" cy="53" rx="3.5" ry="5" fill="${c.skin}"/>
    ${hairFront(c)}${bow}
    ${expression(id)}
  </svg>`;
}
const ink2 = "#2f2544";

export function counsellorAvatar() {
  return `<svg class="av" viewBox="0 0 120 120" aria-hidden="true">
    <circle cx="60" cy="60" r="58" fill="#fbe6ee"/><circle cx="60" cy="60" r="58" fill="none" stroke="#f1cfe0" stroke-width="2"/>
    <g transform="translate(10 8)">${character("calm").replace(/<svg[^>]*>|<\/svg>/g, "")}</g>
    <path d="M96 28c-3-4-9-2-8 3 1 4 8 7 8 7s7-3 8-7c1-5-5-7-8-3Z" fill="none" stroke="#c9b3ef" stroke-width="2"/>
  </svg>`;
}

// ------------------------------------------------------------------ mood faces for the 1-5 scale
export function moodFace(score) {
  const mouths = {
    1: "M15 27q5-6 10 0",
    2: "M15 26q5-3 10 0",
    3: "M15 25h10",
    4: "M15 24q5 4 10 0",
    5: "M14 23q6 7 12 0",
  };
  return `<svg viewBox="0 0 40 40" width="48" height="48" style="flex:none" aria-hidden="true"><circle cx="20" cy="20" r="18" style="fill:var(--m${score})" stroke="#2f2544" stroke-width="1.8"/>
    <circle cx="14.5" cy="17" r="2" fill="#2f2544"/><circle cx="25.5" cy="17" r="2" fill="#2f2544"/>
    <path d="${mouths[score]}" stroke="#2f2544" stroke-width="2" fill="none" stroke-linecap="round"/></svg>`;
}

export function cloud() {
  return `<svg class="cloud" viewBox="0 0 200 130" aria-hidden="true">
    <path d="M48 104c-20 0-32-12-32-28 0-15 12-26 27-26 3-20 20-34 41-34 18 0 33 11 38 27 4-2 8-3 13-3 18 0 31 13 31 30 0 19-14 34-33 34Z" fill="#fff" stroke="#2f2544" stroke-width="3" stroke-linejoin="round"/>
    <path d="M72 70q6 5 12 0M112 70q6 5 12 0" stroke="#2f2544" stroke-width="3" fill="none" stroke-linecap="round"/>
    <path d="M90 84q8 6 16 0" stroke="#2f2544" stroke-width="3" fill="none" stroke-linecap="round"/>
    <ellipse cx="66" cy="82" rx="7" ry="4" fill="#f6b8c8"/><ellipse cx="130" cy="82" rx="7" ry="4" fill="#f6b8c8"/>
    <path d="M176 20c-3-5-11-3-10 3 1 5 10 9 10 9s9-4 10-9c1-6-7-8-10-3Z" fill="#fde8ef" stroke="#2f2544" stroke-width="2.5"/>
    <path d="M40 120h40M100 122h30" stroke="#d9c8f0" stroke-width="3" stroke-linecap="round"/>
  </svg>`;
}

export const pondDeco = {
  vine: `<svg class="deco vine" viewBox="0 0 300 220" aria-hidden="true">
    <path d="M0 30c60-6 110 4 170-10 40-9 80-14 130-4" stroke="#8b5a2b" stroke-width="12" fill="none" stroke-linecap="round"/>
    <path d="M60 30c-4 50 4 110-6 180M120 28c4 40-2 70 6 110M200 18c-2 30 4 50-2 76" stroke="#5f9e4b" stroke-width="3" fill="none"/>
    ${[[60,60],[56,90],[62,120],[54,150],[58,180],[122,60],[118,90],[126,120],[198,44],[204,70]].map(([x,y],i)=>`<ellipse cx="${x + (i%2?8:-8)}" cy="${y}" rx="9" ry="5" transform="rotate(${i%2?30:-30} ${x} ${y})" fill="#6fbf5a"/>`).join("")}
    <ellipse cx="160" cy="20" rx="22" ry="9" fill="#4f9a3f" transform="rotate(-15 160 20)"/><ellipse cx="240" cy="14" rx="20" ry="8" fill="#6fbf5a" transform="rotate(10 240 14)"/>
  </svg>`,
  bush: `<svg class="deco bush" viewBox="0 0 220 160" aria-hidden="true">
    <circle cx="70" cy="110" r="50" fill="#7dc35b"/><circle cx="140" cy="90" r="60" fill="#8fd16a"/><circle cx="200" cy="120" r="45" fill="#6fb34f"/>
    ${[[60,100],[100,80],[140,60],[170,100],[120,120],[190,80],[80,130]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="7" fill="#fde047"/><circle cx="${x}" cy="${y}" r="2.5" fill="#f59e0b"/>`).join("")}
  </svg>`,
  reeds: `<svg class="deco reeds" viewBox="0 0 90 120" aria-hidden="true">
    <path d="M45 120c-2-40-12-70-26-96M45 120c2-44 6-80 4-110M45 120c4-36 16-64 30-88" stroke="#9c8b5a" stroke-width="3" fill="none"/>
    <ellipse cx="19" cy="22" rx="4" ry="12" fill="#d9c79a" transform="rotate(-25 19 22)"/><ellipse cx="49" cy="10" rx="4" ry="12" fill="#d9c79a"/><ellipse cx="75" cy="30" rx="4" ry="12" fill="#d9c79a" transform="rotate(25 75 30)"/>
  </svg>`,
  lily: `<svg class="lily" viewBox="0 0 70 50" aria-hidden="true"><path d="M35 25 62 18a28 16 0 1 1-6-6Z" fill="#4e9c5a"/><ellipse cx="22" cy="36" rx="16" ry="9" fill="#5fae66"/>
    <g transform="translate(40 14)"><ellipse cx="0" cy="0" rx="4" ry="8" fill="#f7a8c4"/><ellipse cx="0" cy="0" rx="4" ry="8" fill="#f48fb4" transform="rotate(50)"/><ellipse cx="0" cy="0" rx="4" ry="8" fill="#f48fb4" transform="rotate(-50)"/></g></svg>`,
  duck: `<svg class="duck" viewBox="0 0 70 50" aria-hidden="true"><ellipse cx="36" cy="34" rx="24" ry="11" fill="#c9a27a"/><path d="M14 30q22-10 40 0" fill="#8a6a4d"/>
    <circle cx="52" cy="20" r="9" fill="#2e7d4f"/><path d="M60 21l9 2-9 3Z" fill="#f2b233"/><circle cx="54" cy="18" r="1.5" fill="#111"/><path d="M45 27h12" stroke="#fff" stroke-width="2"/></svg>`,
};

// ------------------------------------------------------------------ feedback
export function toast(msg, kind = "") {
  let host = $(".toast-host");
  if (!host) {
    host = document.createElement("div");
    host.className = "toast-host";
    host.setAttribute("role", "status");
    host.setAttribute("aria-live", "polite");
    document.body.appendChild(host);
  }
  const t = document.createElement("div");
  t.className = `toast ${kind}`;
  t.textContent = msg;
  host.appendChild(t);
  setTimeout(() => t.remove(), 4200);
}

export function modal({ title, bodyHtml, confirmText = "Confirm", cancelText = "Cancel", danger = false }) {
  return new Promise((resolve) => {
    const bg = document.createElement("div");
    bg.className = "modal-bg";
    bg.innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="mdl-t">
      <h2 id="mdl-t">${esc(title)}</h2><div class="stack">${bodyHtml}</div>
      <div class="actions"><button class="btn btn-ghost" data-v="0">${esc(cancelText)}</button>
      <button class="btn ${danger ? "btn-danger" : "btn-primary"}" data-v="1">${esc(confirmText)}</button></div></div>`;
    const done = (v) => { bg.remove(); document.removeEventListener("keydown", onKey); resolve(v); };
    const onKey = (e) => { if (e.key === "Escape") done(false); };
    bg.addEventListener("click", (e) => {
      if (e.target === bg) done(false);
      const b = e.target.closest("[data-v]");
      if (b) done(b.dataset.v === "1");
    });
    document.addEventListener("keydown", onKey);
    document.body.appendChild(bg);
    $("[data-v='1']", bg).focus();
  });
}

// ------------------------------------------------------------------ dates (server sends local 'YYYY-MM-DDTHH:MM')
export function parseLocal(s) {
  const [d, t = "00:00"] = s.split("T");
  const [y, m, day] = d.split("-").map(Number);
  const [h, mi] = t.split(":").map(Number);
  return new Date(y, m - 1, day, h, mi);
}
export const ymd = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const fmtDay = (d) => d.toLocaleDateString("en-IN", { weekday: "short", month: "short", day: "numeric" });
export const fmtDayLong = (d) => d.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });
export const fmtTime = (d) => d.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", hour12: true }).toUpperCase();
export const fmtShort = (d) => d.toLocaleDateString("en-IN", { month: "short", day: "numeric" });
export const timeRange = (a, b) => `${fmtTime(parseLocal(a))} – ${fmtTime(parseLocal(b))}`;
export const initials = (name) => name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

export function pageHead(iconName, title, sub = "") {
  return `<div class="page-head">${icon(iconName)}<h1>${esc(title)}</h1></div>${sub ? `<p class="page-sub">${esc(sub)}</p>` : `<div style="height:18px"></div>`}`;
}

export function statusBadge(status) {
  const m = { booked: ["lav", "Confirmed"], attended: ["ok", "Attended"], no_show: ["warn", "No-show"], cancelled: ["grey", "Cancelled"] };
  const [cls, label] = m[status] || ["grey", status];
  return `<span class="badge ${cls}">${label}</span>`;
}
