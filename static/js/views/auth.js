import { api } from "../api.js";
import { $, esc, icon, pondDeco, toast } from "../ui.js";
import { helpBody, bindHelp } from "./student.js";

function scene(inner) {
  document.body.innerHTML = `<div class="auth-scene">${pondDeco.vine}${pondDeco.reeds}${pondDeco.bush}
    <main id="main" class="pond">${pondDeco.duck}${pondDeco.lily}${inner}</main></div>`;
}

const helpStrip = `<p class="helpline-strip">Need to talk to someone now? Tele MANAS <a href="tel:14416">14416</a> (free, 24 hours) ·
  Emergency <a href="tel:112">112</a> · <a href="#/help">All help contacts</a></p>`;

export function login(ctx) {
  document.title = "MindMate · Login";
  scene(`<h1>Login</h1><p class="tag">Take a moment. You're not alone.</p>
    <form novalidate>
      <div class="pill-field"><label for="lid">Roll Number:</label><input id="lid" name="login_id" type="text" autocomplete="username" required></div>
      <div class="pill-field"><label for="pw">Password:</label><input id="pw" name="password" type="password" autocomplete="current-password" required></div>
      <p class="tiny center" style="color:#3f6f68;font-weight:700;margin-top:-4px">Staff: use your staff ID as the roll number. · <a href="#/forgot">Forgot password?</a></p>
      <p class="form-error center" role="alert"></p>
      <div class="actions"><button class="btn btn-primary btn-block" type="submit">Sign in ${icon("arrow")}</button>
      <p class="switch">New here? <a href="#/signup">Create an account</a></p></div>
    </form>${helpStrip}`);
  const form = $("form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error");
    err.textContent = "";
    const login_id = form.login_id.value.trim(), password = form.password.value;
    if (!login_id || !password) { err.textContent = "Please enter your roll number and password."; return; }
    const btn = $("button[type=submit]", form);
    btn.disabled = true;
    try {
      const r = await api("/api/auth/login", { method: "POST", body: { login_id, password } });
      ctx.state.me = r.user;
      ctx.state.consentRequired = r.consent_required;
      ctx.go(r.user.role === "student" ? "home" : r.user.role === "counsellor" ? "schedule" : "summary");
    } catch (ex) {
      err.textContent = ex.message;
      btn.disabled = false;
    }
  });
  $("#lid").focus();
}

export function signup(ctx) {
  document.title = "MindMate · Create account";
  scene(`<h1>Create account</h1><p class="tag">For students. It only takes a minute.</p>
    <form novalidate>
      <div class="pill-field"><label for="nm">Name:</label><input id="nm" name="full_name" type="text" autocomplete="name" required maxlength="80"></div>
      <div class="pill-field"><label for="rn">Roll Number:</label><input id="rn" name="roll_no" type="text" autocomplete="username" required maxlength="20"></div>
      <div class="pill-field"><label for="em">Email:</label><input id="em" name="email" type="email" autocomplete="email" required></div>
      <div class="pill-field"><label for="pw">Password:</label><input id="pw" name="password" type="password" autocomplete="new-password" minlength="8" required></div>
      <p class="tiny center" style="color:#3f6f68;font-weight:700;margin-top:-4px">We email you only about your bookings (confirmations, cancellations and reminders). Password: at least 8 characters.</p>
      <p class="form-error center" role="alert"></p>
      <div class="actions"><button class="btn btn-primary btn-block" type="submit">Create account ${icon("arrow")}</button>
      <p class="switch">Already have an account? <a href="#/login">Sign in</a></p></div>
    </form>${helpStrip}`);
  const form = $("form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error");
    err.textContent = "";
    const body = Object.fromEntries(new FormData(form));
    if (!body.full_name.trim() || !body.roll_no.trim() || !body.email.trim() || !body.password) {
      err.textContent = "Please fill in all the fields."; return;
    }
    if (body.password.length < 8) { err.textContent = "Password must be at least 8 characters."; return; }
    const btn = $("button[type=submit]", form);
    btn.disabled = true;
    try {
      const r = await api("/api/auth/signup", { method: "POST", body });
      ctx.state.me = r.user;
      ctx.state.consentRequired = r.consent_required;
      ctx.go("home");
    } catch (ex) {
      err.textContent = ex.message;
      btn.disabled = false;
    }
  });
  $("#nm").focus();
}

export function forgot(ctx) {
  document.title = "MindMate · Forgot password";
  scene(`<h1>Forgot password</h1><p class="tag">We'll email you a link to choose a new one.</p>
    <form novalidate>
      <div class="pill-field"><label for="lid">Roll Number:</label><input id="lid" name="login_id" type="text" autocomplete="username" required></div>
      <p class="form-error center" role="alert"></p>
      <div class="notice hidden" role="status"></div>
      <div class="actions"><button class="btn btn-primary btn-block" type="submit">Email me a reset link ${icon("arrow")}</button>
      <p class="switch">Remembered it? <a href="#/login">Sign in</a></p></div>
    </form>${helpStrip}`);
  const form = $("form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error"), ok = $(".notice", form);
    err.textContent = "";
    const login_id = form.login_id.value.trim();
    if (!login_id) { err.textContent = "Please enter your roll number."; return; }
    const btn = $("button[type=submit]", form);
    btn.disabled = true;
    try {
      const r = await api("/api/auth/forgot", { method: "POST", body: { login_id } });
      ok.textContent = r.email_enabled ? r.message
        : "Email isn't switched on for this MindMate site yet, so we can't send a reset link. Please ask the project team to reset it for you.";
      ok.classList.remove("hidden");
    } catch (ex) {
      err.textContent = ex.message;
      btn.disabled = false;
    }
  });
  $("#lid").focus();
}

export function reset(ctx) {
  document.title = "MindMate · New password";
  const token = ctx.query.get("token") || "";
  scene(`<h1>New password</h1><p class="tag">Choose a new password for MindMate.</p>
    <form novalidate>
      <div class="pill-field"><label for="pw">New password:</label><input id="pw" name="password" type="password" autocomplete="new-password" minlength="8" required></div>
      <div class="pill-field"><label for="pw2">Repeat it:</label><input id="pw2" name="password2" type="password" autocomplete="new-password" minlength="8" required></div>
      <p class="tiny center" style="color:#3f6f68;font-weight:700;margin-top:-4px">At least 8 characters.</p>
      <p class="form-error center" role="alert"></p>
      <div class="actions"><button class="btn btn-primary btn-block" type="submit">Save new password ${icon("arrow")}</button>
      <p class="switch"><a href="#/forgot">Send a new link</a> · <a href="#/login">Sign in</a></p></div>
    </form>`);
  const form = $("form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $(".form-error");
    err.textContent = "";
    const password = form.password.value;
    if (password.length < 8) { err.textContent = "Password must be at least 8 characters."; return; }
    if (password !== form.password2.value) { err.textContent = "The two passwords don't match."; return; }
    const btn = $("button[type=submit]", form);
    btn.disabled = true;
    try {
      await api("/api/auth/reset", { method: "POST", body: { token, password } });
      try { await api("/api/auth/logout", { method: "POST" }); } catch { /* ignore */ }
      ctx.state.me = null;
      toast("Password changed. Please sign in with your new password.");
      ctx.go("login");
    } catch (ex) {
      err.textContent = ex.message;
      btn.disabled = false;
    }
  });
  $("#pw").focus();
}

// P03-US11: shown on first use; nothing else opens until it is accepted.
export function consent(ctx) {
  const d = ctx.state.content.disclaimer;
  document.title = "MindMate · Before you start";
  document.body.innerHTML = `<div class="consent-wrap"><main id="main" class="card consent stack-lg">
    <div><p class="logo" style="margin-bottom:10px">Mind<span style="color:var(--primary)">Mate</span></p>
      <h1>${esc(d.title)}</h1><p class="muted" style="margin-top:6px">Hi ${esc(ctx.state.me.first_name)}, please read this before using MindMate.</p></div>
    <ul>${d.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>
    <div class="emergency-box"><h3>${esc(d.emergency_heading)}</h3><ul>${d.emergency.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      <p class="small" style="margin-top:8px"><a href="#/help">Open the Help screen</a></p></div>
    <label class="check"><input type="checkbox" id="agree"><span>${esc(d.checkbox)}</span></label>
    <p class="form-error" role="alert"></p>
    <div class="row"><button class="btn btn-primary" id="accept" disabled>${esc(d.accept)} ${icon("arrow")}</button>
      <button class="btn btn-ghost" id="decline">${esc(d.decline)}</button></div>
  </main></div>`;
  const agree = $("#agree"), accept = $("#accept");
  agree.addEventListener("change", () => (accept.disabled = !agree.checked));
  accept.addEventListener("click", async () => {
    accept.disabled = true;
    try {
      await api("/api/consent", { method: "POST", body: { accept: true } });
      ctx.state.consentRequired = false;
      toast("Thanks. Welcome to MindMate.");
      ctx.go("home");
    } catch (ex) {
      $(".form-error").textContent = ex.message;
      accept.disabled = false;
    }
  });
  $("#decline").addEventListener("click", () => ctx.signOut());
}

// Help is reachable before sign-in and before consent: safety information must never be gated.
export function publicHelp(ctx) {
  document.title = "MindMate · Help";
  const back = ctx.state.me ? "#/" : "#/login";
  document.body.innerHTML = `<header class="topbar"><a class="logo" href="${back}">Mind<span>Mate</span></a>
    <a class="btn btn-ghost btn-sm" style="margin-left:auto" href="${back}">${icon("left")} Back</a></header>
    <main id="main">${helpBody(ctx.state.content, { lowMood: false, signedIn: false })}</main>`;
  bindHelp($("main"));
}
