import { api, setAuthHandler } from "./api.js";
import { $, esc, icon, initials } from "./ui.js";
import * as auth from "./views/auth.js";
import * as student from "./views/student.js";
import * as staff from "./views/staff.js";

const state = { me: null, consentRequired: false, content: null };

// Which screens each role may open. Server enforces the same rules; this only shapes navigation.
const ROUTES = {
  student: {
    home: student.home, checkin: student.checkin, trend: student.trend, book: student.book,
    bookings: student.bookings, faqs: student.faqs, help: student.help, resources: student.resources,
    relax: student.relax, feedback: student.feedback,
  },
  counsellor: { schedule: staff.schedule, availability: staff.availability, faqs: student.faqs, help: student.help, feedback: student.feedback },
  coordinator: { summary: staff.summary, "peer-feedback": staff.peerFeedback, help: student.help, feedback: student.feedback },
};
const HOME = { student: "home", counsellor: "schedule", coordinator: "summary" };

const NAV = {
  student: [["home", "Dashboard", "home"], ["checkin", "Check-in", "smile"], ["book", "Book Session", "calendar"], ["faqs", "FAQs", "help"]],
  counsellor: [["schedule", "My Bookings", "calendar"], ["availability", "Availability", "calplus"], ["faqs", "FAQs", "help"]],
  coordinator: [["summary", "Summary", "chart"], ["peer-feedback", "Peer testing", "clipboard"]],
};
const MOBILE = {
  student: [["home", "Home", "home"], ["checkin", "Check-in", "smile"], ["bookings", "Bookings", "calendar"], ["faqs", "FAQs", "help"], ["help", "Help", "lifebuoy"]],
  counsellor: [["schedule", "Bookings", "calendar"], ["availability", "Availability", "calplus"], ["help", "Help", "lifebuoy"]],
  coordinator: [["summary", "Summary", "chart"], ["peer-feedback", "Testing", "clipboard"], ["help", "Help", "lifebuoy"]],
};
const MENU = {
  student: [["trend", "My Trend", "chart"], ["bookings", "My Bookings", "calendar"], ["resources", "Self-care cards", "leaf"], ["relax", "Relax", "wind"], ["help", "Help & contacts", "lifebuoy"], ["feedback", "Give feedback", "message"]],
  counsellor: [["help", "Help & contacts", "lifebuoy"], ["feedback", "Give feedback", "message"]],
  coordinator: [["help", "Help & contacts", "lifebuoy"], ["feedback", "Give feedback", "message"]],
};

export function go(name, query = "") {
  const target = `#/${name}${query ? "?" + query : ""}`;
  if (location.hash === target) route();
  else location.hash = target;
}

function parseHash() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [name, qs = ""] = raw.split("?");
  return [name, new URLSearchParams(qs)];
}

async function refreshMe() {
  const r = await api("/api/me");
  state.me = r.user;
  state.consentRequired = !!r.consent_required;
}

setAuthHandler((e) => {
  if (e.status === 401) { state.me = null; go("login"); }
  else if (e.code === "consent_required") { state.consentRequired = true; route(); }
});

function shell(active) {
  const role = state.me.role;
  const nav = NAV[role].map(([r, label]) => `<a href="#/${r}" class="${r === active ? "active" : ""}">${label}</a>`).join("");
  const mob = MOBILE[role];
  document.body.innerHTML = `
    <a href="#main" class="sr-only">Skip to content</a>
    <header class="topbar">
      <a class="logo" href="#/${HOME[role]}">Mind<span>Mate</span></a>
      <nav class="nav" aria-label="Main">${nav}<a href="#/help" class="help-pill ${active === "help" ? "active" : ""}">Help</a></nav>
      <div class="menu-wrap">
        <button class="avatar-btn" aria-haspopup="true" aria-expanded="false" aria-label="Account menu">${esc(initials(state.me.full_name))}</button>
        <div class="menu hidden" role="menu">
          <div class="who"><b>${esc(state.me.full_name)}</b><div class="muted small">${esc(state.me.login_id)} · ${esc(role[0].toUpperCase() + role.slice(1))}</div></div>
          ${MENU[role].map(([r, label, ic]) => `<a role="menuitem" href="#/${r}">${icon(ic)}${label}</a>`).join("")}
          <button role="menuitem" data-logout>${icon("logout")}Sign out</button>
        </div>
      </div>
    </header>
    <main id="main" tabindex="-1"><div class="loading">Loading…</div></main>
    <nav class="bottomnav n${mob.length}" aria-label="Main">${mob
      .map(([r, label, ic]) => `<a href="#/${r}" class="${r === active ? "active" : ""} ${r === "help" ? "help" : ""}">${icon(ic)}${label}</a>`)
      .join("")}</nav>`;
  const btn = $(".avatar-btn"), menu = $(".menu");
  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    menu.classList.toggle("hidden");
    btn.setAttribute("aria-expanded", String(!menu.classList.contains("hidden")));
  });
  $("[data-logout]").addEventListener("click", signOut);
  return $("main");
}

export async function signOut() {
  try { await api("/api/auth/logout", { method: "POST" }); } catch { /* ignore */ }
  state.me = null;
  state.consentRequired = false;
  go("login");
}

async function route() {
  const [name, query] = parseHash();
  const ctx = { state, go, query, refreshMe, signOut };
  if (!state.me) {
    if (name === "signup") return auth.signup(ctx);
    if (name === "help") return auth.publicHelp(ctx);
    if (name !== "login") return go("login");
    return auth.login(ctx);
  }
  if (state.consentRequired && name !== "help") return auth.consent(ctx);
  if (state.consentRequired && name === "help") return auth.publicHelp(ctx);
  const routes = ROUTES[state.me.role];
  if (!routes[name]) return go(HOME[state.me.role]);
  const main = shell(name);
  window.scrollTo(0, 0);
  try {
    await routes[name](main, ctx);
  } catch (e) {
    if (e.status === 401 || e.code === "consent_required") return;
    main.innerHTML = `<div class="notice warn">${icon("info")}<div>${esc(e.message || "Something went wrong.")}</div></div>`;
  }
  document.title = `MindMate · ${($("h1", main)?.textContent || "").trim() || "Wellbeing"}`;
}

async function start() {
  try {
    state.content = await api("/api/content");
    await refreshMe();
  } catch (e) {
    document.body.innerHTML = `<main><div class="notice warn">${icon("info")}<div>${esc(e.message)}</div></div></main>`;
    return;
  }
  window.addEventListener("hashchange", route);
  document.addEventListener("click", () => $(".menu")?.classList.add("hidden"));
  route();
}

start();
