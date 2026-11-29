import { api } from "../api.js";
import { lineChart, weekChart } from "../charts.js";
import {
  $, $$, character, cloud, counsellorAvatar, esc, fmtDay, fmtDayLong, fmtShort, fmtTime, icon, modal,
  moodFace, pageHead, parseLocal, statusBadge, timeRange, toast, ymd,
} from "../ui.js";

const scoreLabel = (content, s) => content.mood_scale.find((m) => m.score === s)?.label ?? s;
const emotionLabel = (content, id) => content.emotions.find((e) => e.id === id)?.label ?? "";

// =================================================================== Dashboard
export async function home(main, ctx) {
  const { content, me } = ctx.state;
  const [ci, bk] = await Promise.all([api("/api/checkins?days=7"), api("/api/bookings")]);
  const today = ymd(new Date());
  const todays = ci.checkins.filter((c) => c.checkin_date === today);
  const next = bk.upcoming[0];

  const checkinCard = todays.length
    ? `<div class="card tint-lav checkin-cta">${moodFace(todays[todays.length - 1].score)}
        <div><h3>You checked in today</h3><p class="muted">Feeling: ${esc(scoreLabel(content, todays[todays.length - 1].score))}${
          todays[todays.length - 1].emotion ? ` · ${esc(emotionLabel(content, todays[todays.length - 1].emotion))}` : ""}</p></div>
        <span class="spacer"></span><a class="btn btn-ghost" href="#/checkin">Check in again</a></div>`
    : `<div class="card tint-lav checkin-cta"><div class="faces">${[1, 2, 3, 4, 5].map(moodFace).join("")}</div>
        <div><h3>How are you feeling today?</h3><p class="muted">A quick check-in helps you notice how you feel over time.</p></div>
        <span class="spacer"></span><a class="btn btn-primary" href="#/checkin">Check in ${icon("arrow")}</a></div>`;

  const sessionCard = next
    ? (() => {
        const s = parseLocal(next.starts_at);
        return `<div class="card"><div class="card-title">${icon("calendar")}<h3>Your Upcoming Session</h3></div>
          <div class="session-box">
            <div class="date-chip"><b>${esc(fmtDay(s))}</b><span>${esc(timeRange(next.starts_at, next.ends_at))}</span></div>
            <div class="who-box">${counsellorAvatar()}<div><b>${esc(next.counsellor)}</b><span class="muted small">${esc(next.title || "")}</span>
              <div class="muted small">${icon("pin", "").replace("<svg", '<svg style="width:14px;height:14px;vertical-align:-2px"')} ${esc(next.location)}</div></div></div>
          </div>
          <div class="center" style="margin-top:16px"><a class="btn btn-ghost btn-sm" href="#/bookings">View Details ${icon("arrow")}</a></div></div>`;
      })()
    : `<div class="card"><div class="card-title">${icon("calendar")}<h3>Your Upcoming Session</h3></div>
        <div class="empty" style="padding:10px">${icon("calendar")}<p>You have no upcoming sessions.</p>
        <p style="margin-top:10px"><a class="btn btn-soft btn-sm" href="#/book">Book a session</a></p></div></div>`;

  main.innerHTML = `
    <section class="hero">
      <div><h1>Hi ${esc(me.first_name)}! ${icon("sparkle")}</h1><p>Take a moment. You're not alone. ${icon("heart")}</p></div>
      ${cloud()}
    </section>
    <div class="stack-lg">
      ${checkinCard}
      <div class="dash">
        <div class="col">
          ${sessionCard}
          <div class="card"><div class="card-title">${icon("chart")}<h3>Your Check-ins This Week</h3></div>
            <div class="week-wrap"><div class="chart">${weekChart(ci.checkins)}</div>
              <div class="encourage">${icon("heart")}<div><b>You're doing great!</b><p class="small muted">Taking time to check in with yourself is a big step. Keep going!</p></div></div>
            </div>
            <p style="margin-top:8px"><a class="small" href="#/trend">See your 30-day trend</a></p></div>
        </div>
        <div class="col">
          <a class="card tile" href="#/book"><span class="ico">${icon("calplus")}</span><span><b>Book a</b><br>Counsellor Session</span>${icon("right", "chev")}</a>
          <a class="card tile" href="#/faqs"><span class="ico">${icon("help")}</span><b>FAQs</b>${icon("right", "chev")}</a>
          <a class="card tile tint-pink" href="#/help"><span class="ico">${icon("lifebuoy")}</span><span><b>Need Help?</b><br><span class="small muted">Helplines and counsellor contacts</span></span>${icon("right", "chev")}</a>
          <div class="quick">
            <a class="card" href="#/resources">${icon("leaf")}<b>Self-care</b><span class="tiny muted">Sleep, study, connection</span></a>
            <a class="card" href="#/relax">${icon("wind")}<b>Relax</b><span class="tiny muted">3-min breathing</span></a>
            <a class="card" href="#/trend">${icon("chart")}<b>My Trend</b><span class="tiny muted">Last 30 days</span></a>
          </div>
          <div class="card tint-yellow"><div class="row" style="flex-wrap:nowrap">${icon("bulb").replace("<svg", '<svg style="width:30px;height:30px;flex:none;color:#b7791f"')}
            <div><b>Curious about counselling?</b><p class="small muted">Check out our FAQs for common questions.</p></div>
            <a class="icon-btn" href="#/faqs" aria-label="Open FAQs">${icon("right")}</a></div></div>
        </div>
      </div>
    </div>`;
}

// =================================================================== P03-US01 Mood check-in
export async function checkin(main, ctx) {
  const { content } = ctx.state;
  let score = null, emotion = null;
  main.innerHTML = `
    <div class="grid-pink"><div class="checkin-layout">
      <div class="window-box"><div class="bar"><i></i>${icon("x")}</div>
        <div class="body"><h1>What type of emotion are you feeling today?</h1>
        <p class="center small muted" style="margin-top:10px">Optional: tap one that fits.</p></div></div>
      <div class="emotions" role="group" aria-label="Emotion (optional)">${content.emotions
        .map((e) => `<button type="button" class="emotion" data-emotion="${e.id}" aria-pressed="false">${character(e.id, { label: e.label })}<span>${esc(e.label)}</span></button>`)
        .join("")}</div>
    </div></div>
    <form class="card stack-lg" style="margin-top:18px" novalidate>
      <div><h2>How would you rate your mood right now?</h2><p class="muted small">1 is very low, 5 is very good.</p></div>
      <div class="scale" role="radiogroup" aria-label="Mood score">${content.mood_scale
        .map((m) => `<button type="button" role="radio" aria-checked="false" aria-pressed="false" data-score="${m.score}">${moodFace(m.score)}<span class="num">${m.score}</span>${esc(m.label)}</button>`)
        .join("")}</div>
      <label class="field"><span>Anything you'd like to note? <span class="muted">(optional)</span></span>
        <textarea name="note" maxlength="500" placeholder="For example: what happened today, or what helped."></textarea>
        <span class="tiny muted" data-count>0 / 500</span></label>
      <div class="notice">${icon("shield")}<div class="small">Only you can see your check-ins. Counsellors and the wellness cell cannot see them.</div></div>
      <p class="form-error" role="alert"></p>
      <div class="row"><button class="btn btn-primary" type="submit">Save check-in ${icon("check")}</button><a class="btn btn-ghost" href="#/trend">My Trend</a></div>
    </form>`;

  $$(".emotion", main).forEach((b) => b.addEventListener("click", () => {
    const on = b.getAttribute("aria-pressed") !== "true";
    $$(".emotion", main).forEach((x) => x.setAttribute("aria-pressed", "false"));
    b.setAttribute("aria-pressed", String(on));
    emotion = on ? b.dataset.emotion : null;
  }));
  $$(".scale button", main).forEach((b) => b.addEventListener("click", () => {
    $$(".scale button", main).forEach((x) => { x.setAttribute("aria-pressed", "false"); x.setAttribute("aria-checked", "false"); });
    b.setAttribute("aria-pressed", "true");
    b.setAttribute("aria-checked", "true");
    score = Number(b.dataset.score);
    $(".form-error", main).textContent = "";
  }));
  const ta = $("textarea", main);
  ta.addEventListener("input", () => ($("[data-count]", main).textContent = `${ta.value.length} / 500`));

  $("form", main).addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!score) { $(".form-error", main).textContent = "Please choose a mood from 1 to 5."; return; }
    const btn = $("button[type=submit]", main);
    btn.disabled = true;
    try {
      const r = await api("/api/checkins", { method: "POST", body: { score, emotion, note: ta.value } });
      if (r.show_help) {
        ctx.go("help", "from=checkin"); // US01: low score routes to Help contacts, with no advice
      } else {
        toast(r.message);
        ctx.go("home");
      }
    } catch (ex) {
      $(".form-error", main).textContent = ex.message;
      btn.disabled = false;
    }
  });
}

// =================================================================== P03-US05 My Trend
export async function trend(main, ctx) {
  const { content } = ctx.state;
  const t = content.trend;
  const r = await api("/api/checkins?days=30");
  const list = r.checkins;
  const now = new Date();
  const from = parseLocal(r.since + "T00:00");

  const chart = list.length >= t.min_checkins
    ? `<div class="chart">${lineChart(list, { from, to: now, scale: content.mood_scale })}</div>`
    : `<div class="empty">${icon("chart")}<p>${esc(t.not_enough.replace("{n}", list.length))}</p>
        <p style="margin-top:12px"><a class="btn btn-soft btn-sm" href="#/checkin">Check in now</a></p></div>`;

  // Mood calendar for this month (from the design's "Mood Chart" page) - needs this month's check-ins.
  const monthStart = new Date(now.getFullYear(), now.getMonth(), 1);
  const daysBack = Math.ceil((now - monthStart) / 86400000) + 1;
  const monthData = daysBack > 30 ? (await api(`/api/checkins?days=${daysBack}`)).checkins : list;
  const byDay = {};
  monthData.forEach((c) => (byDay[c.checkin_date] ||= []).push(c.score));
  const lead = (monthStart.getDay() + 6) % 7;
  const nDays = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate();
  let cells = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((d) => `<div class="dh">${d}</div>`).join("");
  for (let i = 0; i < lead; i++) cells += `<div></div>`;
  for (let d = 1; d <= nDays; d++) {
    const key = ymd(new Date(now.getFullYear(), now.getMonth(), d));
    const v = byDay[key];
    const avg = v ? Math.round(v.reduce((a, b) => a + b, 0) / v.length) : null;
    const isToday = d === now.getDate();
    const future = d > now.getDate();
    cells += `<div class="d ${avg ? "m" + avg : ""} ${isToday ? "today" : ""} ${future ? "out" : ""}" title="${esc(key)}${avg ? `: ${esc(scoreLabel(content, avg))}` : ""}">${d}</div>`;
  }

  const recent = [...list].reverse().slice(0, 15);
  main.innerHTML = `${pageHead("chart", t.title, t.subtitle)}
    <div class="stack-lg">
      <div class="card">${chart}<p class="tiny muted" style="margin-top:10px">${esc(t.note)}</p></div>
      <div class="two-col">
        <div class="card"><div class="card-title">${icon("calendar")}<h3>Mood calendar · ${esc(now.toLocaleDateString("en-IN", { month: "long", year: "numeric" }))}</h3></div>
          <div class="mood-cal">${cells}</div>
          <div class="legend" style="margin-top:14px">${content.mood_scale.map((m) => `<span><i class="m${m.score}"></i>${m.score} ${esc(m.label)}</span>`).join("")}</div></div>
        <div class="card tint-yellow"><div class="card-title">${icon("bulb")}<h3>A moment to reflect</h3></div>
          <p>${esc(t.reflection_prompt)}</p>
          <p class="small muted" style="margin-top:12px">You checked in ${list.length} time${list.length === 1 ? "" : "s"} in the last 30 days.</p></div>
      </div>
      <div class="card"><div class="card-title">${icon("clipboard")}<h3>Recent check-ins</h3></div>
        ${recent.length ? recent.map((c) => `<div class="list-item">${moodFace(c.score).replace("<svg", '<svg style="width:36px;height:36px;flex:none"')}
          <div style="min-width:0"><b>${esc(scoreLabel(content, c.score))}</b>${c.emotion ? ` <span class="badge lav">${esc(emotionLabel(content, c.emotion))}</span>` : ""}
            <div class="tiny muted">${esc(parseLocal(c.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }))}</div>
            ${c.note ? `<p class="small" style="margin-top:4px;overflow-wrap:anywhere">${esc(c.note)}</p>` : ""}</div>
          <span class="spacer"></span><button class="icon-btn" data-del="${c.id}" aria-label="Delete this check-in">${icon("trash")}</button></div>`).join("")
          : `<p class="muted">No check-ins yet.</p>`}
        <p class="tiny muted" style="margin-top:12px">Only you can see these. You can delete any check-in.</p></div>
    </div>`;

  $$("[data-del]", main).forEach((b) => b.addEventListener("click", async () => {
    if (!(await modal({ title: "Delete this check-in?", bodyHtml: "<p>This permanently removes it. It can't be undone.</p>", confirmText: "Delete", danger: true }))) return;
    try {
      await api(`/api/checkins/${b.dataset.del}`, { method: "DELETE" });
      toast("Check-in deleted.");
      trend(main, ctx);
    } catch (ex) { toast(ex.message, "bad"); }
  }));
}

// =================================================================== P03-US07 / US08 Book a session
export async function book(main, ctx) {
  const { content } = ctx.state;
  const b = content.booking;
  const r = await api("/api/slots");
  const byDate = {};
  r.slots.forEach((s) => (byDate[s.starts_at.slice(0, 10)] ||= []).push(s));
  const start = new Date(); start.setHours(0, 0, 0, 0);
  let week = 0, selected = null;
  // The window is "now + 14 days", which can reach a 15th calendar day: add a third page only if needed.
  const lastDay = r.slots.length ? parseLocal(r.slots[r.slots.length - 1].starts_at) : start;
  const maxWeek = Math.min(2, Math.floor((new Date(lastDay).setHours(0, 0, 0, 0) - start) / (7 * 86400000)));
  const counsellorName = r.slots[0]?.counsellor || content.campus_counsellor.name;
  const counsellorTitle = r.slots[0]?.title || content.campus_counsellor.title;

  main.innerHTML = `${pageHead("calplus", b.title, b.subtitle)}
    <div class="card"><div class="book-layout">
      <div class="counsellor-card">${counsellorAvatar()}<div><b>${esc(counsellorName)}</b><div class="small muted">${esc(counsellorTitle)}</div>
        <span class="badge lav" style="margin-top:8px">Available for the next 2 weeks</span></div></div>
      <div><div class="cal-head"><button class="icon-btn" data-prev aria-label="Previous week">${icon("left")}</button>
        <h3 data-range></h3><button class="icon-btn" data-next aria-label="Next week">${icon("right")}</button></div>
        <div class="cal" data-cal></div></div>
    </div>
    <div class="row" style="margin-top:18px">
      <div class="notice" style="flex:1;min-width:240px">${icon("shield")}<div class="small">${esc(b.privacy)}</div></div>
      <button class="btn btn-primary" data-confirm disabled>${esc(b.confirm)} ${icon("arrow")}</button>
    </div>
    <p class="small muted" data-selected style="margin-top:10px"></p></div>`;

  function renderWeek() {
    const days = [...Array(7)].map((_, i) => new Date(start.getTime() + (week * 7 + i) * 86400000));
    $("[data-range]", main).textContent = `${fmtShort(days[0])} – ${fmtShort(days[6])}`;
    $("[data-prev]", main).disabled = week === 0;
    $("[data-next]", main).disabled = week === maxWeek;
    $("[data-cal]", main).innerHTML = r.slots.length === 0 && week === 0
      ? `<div class="empty" style="grid-column:1/-1">${icon("calendar")}<p>${esc(b.empty)}</p></div>`
      : days.map((d) => {
          const list = byDate[ymd(d)] || [];
          return `<div class="day ${list.length ? "" : "off"}"><div class="dname">${d.toLocaleDateString("en-IN", { weekday: "short" })}<span>${d.getDate()} ${d.toLocaleDateString("en-IN", { month: "short" })}</span></div>
            ${list.length ? list.map((s) => `<button class="slot" data-slot="${s.id}" aria-pressed="${selected?.id === s.id}" aria-label="${esc(fmtDayLong(parseLocal(s.starts_at)))} at ${esc(fmtTime(parseLocal(s.starts_at)))}">${esc(fmtTime(parseLocal(s.starts_at)))}</button>`).join("") : `<div class="none">—</div>`}</div>`;
        }).join("");
    $$("[data-slot]", main).forEach((btn) => btn.addEventListener("click", () => {
      selected = r.slots.find((s) => s.id === Number(btn.dataset.slot));
      $$("[data-slot]", main).forEach((x) => x.setAttribute("aria-pressed", String(x === btn)));
      $("[data-confirm]", main).disabled = false;
      $("[data-selected]", main).textContent = `Selected: ${fmtDayLong(parseLocal(selected.starts_at))}, ${timeRange(selected.starts_at, selected.ends_at)}`;
    }));
  }
  $("[data-prev]", main).addEventListener("click", () => { week = Math.max(0, week - 1); renderWeek(); });
  $("[data-next]", main).addEventListener("click", () => { week = Math.min(maxWeek, week + 1); renderWeek(); });
  renderWeek();

  $("[data-confirm]", main).addEventListener("click", async () => {
    if (!selected) return;
    const s = parseLocal(selected.starts_at);
    const ok = await modal({
      title: "Confirm your booking",
      bodyHtml: `<div class="list-item"><div class="date-chip" style="min-width:0;padding:10px 14px"><b>${esc(fmtDay(s))}</b><span>${esc(timeRange(selected.starts_at, selected.ends_at))}</span></div>
        <div><b>${esc(selected.counsellor)}</b><div class="small muted">${esc(selected.location)}</div></div></div>
        <p class="small muted">${esc(b.privacy)} You can cancel any time before the session in My Bookings.</p>`,
      confirmText: "Confirm booking",
    });
    if (!ok) return;
    try {
      const res = await api("/api/bookings", { method: "POST", body: { slot_id: selected.id } });
      const bk = res.booking;
      main.innerHTML = `<div class="card center stack-lg" style="max-width:560px;margin:20px auto">
        <div style="width:72px;height:72px;margin:0 auto;border-radius:50%;background:var(--ok-bg);color:var(--ok-ink);display:grid;place-items:center">${icon("check").replace("<svg", '<svg style="width:36px;height:36px"')}</div>
        <div><h1>You're booked!</h1><p class="muted" style="margin-top:6px">${esc(fmtDayLong(parseLocal(bk.starts_at)))}, ${esc(timeRange(bk.starts_at, bk.ends_at))}<br>${esc(bk.counsellor)} · ${esc(bk.location)}</p></div>
        <p class="small muted">You'll get a reminder email the day before.</p>
        <div class="row" style="justify-content:center"><a class="btn btn-primary" href="#/bookings">My Bookings</a><a class="btn btn-ghost" href="#/home">Home</a></div></div>`;
    } catch (ex) {
      toast(ex.message, "bad");
      book(main, ctx); // refresh: the slot may have been taken
    }
  });
}

// =================================================================== P03-US08 / US15 My Bookings
export async function bookings(main, ctx) {
  const [r, inbox] = await Promise.all([api("/api/bookings"), api("/api/inbox")]);
  let tab = ctx.query.get("tab") === "past" ? "past" : "upcoming";
  main.innerHTML = `${pageHead("calendar", "My Bookings", "Your counselling sessions. Only you can see this list.")}
    <div class="row"><div class="tabs" role="tablist">
      <button role="tab" data-tab="upcoming">Upcoming (${r.upcoming.length})</button><button role="tab" data-tab="past">Past & cancelled (${r.past.length})</button></div>
      <span class="spacer"></span><a class="btn btn-soft btn-sm" href="#/book">${icon("plus")} Book a session</a></div>
    <div data-list></div>
    <div class="card" style="margin-top:22px"><div class="card-title">${icon("bell")}<h3>Reminders</h3></div>
      <p class="small muted" style="margin-bottom:12px">Reminder emails sent to you the day before a session.</p>
      ${inbox.messages.length ? inbox.messages.map((m) => `<details class="list-item" style="display:block"><summary style="cursor:pointer"><b>${esc(m.subject)}</b>
        <span class="tiny muted"> · ${esc(parseLocal(m.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }))}</span></summary>
        <pre style="white-space:pre-wrap;font:inherit;margin:10px 0 0" class="small">${esc(m.body)}</pre></details>`).join("")
        : `<p class="muted small">No reminders yet.</p>`}</div>`;

  function item(b, upcoming) {
    const s = parseLocal(b.starts_at);
    return `<div class="list-item"><div class="date-chip" style="min-width:120px;padding:12px 14px"><b>${esc(fmtDay(s))}</b><span>${esc(timeRange(b.starts_at, b.ends_at))}</span></div>
      <div style="min-width:0"><b>${esc(b.counsellor)}</b><div class="small muted">${esc(b.location)}</div><div style="margin-top:6px">${statusBadge(b.status)}
      ${b.reminder_sent_at ? `<span class="badge grey">${icon("bell").replace("<svg", '<svg style="width:12px;height:12px"')} Reminder sent</span>` : ""}</div></div>
      <span class="spacer"></span>${upcoming && b.can_cancel ? `<button class="btn btn-danger btn-sm" data-cancel="${b.id}">Cancel</button>` : ""}</div>`;
  }
  function render() {
    $$("[data-tab]", main).forEach((t) => t.setAttribute("aria-selected", String(t.dataset.tab === tab)));
    const list = r[tab];
    $("[data-list]", main).innerHTML = list.length
      ? list.map((b) => item(b, tab === "upcoming")).join("")
      : `<div class="card empty">${icon("calendar")}<p>${tab === "upcoming" ? "No upcoming sessions." : "Nothing here yet."}</p></div>`;
    $$("[data-cancel]", main).forEach((btn) => btn.addEventListener("click", async () => {
      const b = r.upcoming.find((x) => x.id === Number(btn.dataset.cancel));
      const ok = await modal({ title: "Cancel this session?", bodyHtml: `<p>${esc(fmtDayLong(parseLocal(b.starts_at)))}, ${esc(timeRange(b.starts_at, b.ends_at))}</p><p class="small muted">The slot will be freed for other students, and no reminder will be sent.</p>`, confirmText: "Cancel session", cancelText: "Keep it", danger: true });
      if (!ok) return;
      try {
        await api(`/api/bookings/${b.id}/cancel`, { method: "POST" });
        toast("Session cancelled.");
        bookings(main, ctx);
      } catch (ex) { toast(ex.message, "bad"); }
    }));
  }
  $$("[data-tab]", main).forEach((t) => t.addEventListener("click", () => { tab = t.dataset.tab; render(); }));
  render();
}

// =================================================================== P03-US10 FAQs
export async function faqs(main, ctx) {
  const { content } = ctx.state;
  main.innerHTML = `${pageHead("help", "FAQs", "What to expect from counselling.")}
    <div class="faq">${content.faqs.map((f, i) => `<details ${i === 0 ? "open" : ""}><summary>${icon("right", "chev-r")}<span>${esc(f.q)}</span>${icon("down", "chev-d")}</summary>
      <div class="answer">${esc(f.a)}</div></details>`).join("")}</div>
    <div class="footer-note">${icon("heart")}<div><b>${esc(content.faq_footer.split(":")[0])}:</b> ${esc(content.faq_footer.split(":").slice(1).join(":"))}</div></div>
    ${ctx.state.me.role === "student" ? `<p style="margin-top:18px" class="row"><a class="btn btn-primary" href="#/book">Book a session</a><a class="btn btn-ghost" href="#/help">Help contacts</a></p>` : ""}`;
}

// =================================================================== P03-US02 Help
export function helpBody(content, { lowMood, signedIn }) {
  const cc = content.campus_counsellor;
  const copyBtn = (n) => `<button class="btn btn-ghost btn-sm" data-copy="${esc(n)}">${icon("copy")} Copy</button>`;
  const verifiedLine = (h) => h.verified
    ? `<p class="tiny muted" style="margin-top:12px">${icon("check").replace("<svg", '<svg style="width:12px;height:12px;vertical-align:-1px"')} Verified ${esc(h.checked_on)} · ${esc(h.source)}</p>`
    : `<p style="margin-top:12px"><span class="badge warn">Placeholder: to be verified before release</span></p>`;
  return `${pageHead("lifebuoy", "Help & support contacts", content.help_intro)}
    ${lowMood ? `<div class="notice pink" style="margin-bottom:18px" role="status">${icon("heart")}<div><b>${esc(content.low_mood_message)}</b></div></div>` : ""}
    <div class="help-grid">
      ${content.helplines.map((h) => `<div class="card helpline"><h3>${esc(h.name)}</h3>
        ${h.numbers.map((n) => `<div style="margin-top:10px"><div class="tiny muted">${esc(n.label)}</div><div class="num-big">${esc(n.display)}</div>
          <div class="call-row"><a class="btn btn-primary btn-sm" href="tel:${esc(n.dial)}">${icon("phone")} Call ${esc(n.display)}</a>${copyBtn(n.display)}</div></div>`).join("")}
        <p class="small" style="margin-top:12px">${esc(h.description)}</p><p class="small muted">${icon("clock").replace("<svg", '<svg style="width:14px;height:14px;vertical-align:-2px"')} ${esc(h.hours)}</p>
        ${verifiedLine(h)}</div>`).join("")}
      <div class="card helpline tint-lav"><div class="row" style="flex-wrap:nowrap">${counsellorAvatar().replace('class="av"', 'class="av" style="width:64px;height:64px;flex:none"')}
        <div><h3>${esc(cc.name)}</h3><div class="small muted">${esc(cc.title)}</div></div></div>
        <div class="num-big" style="font-size:1.5rem;margin-top:12px">${esc(cc.phone.display)}</div>
        <div class="call-row"><a class="btn btn-primary btn-sm" href="tel:${esc(cc.phone.dial)}">${icon("phone")} Call</a>
          <a class="btn btn-ghost btn-sm" href="mailto:${esc(cc.email)}">${icon("mail")} Email</a>${copyBtn(cc.phone.display)}</div>
        <p class="small" style="margin-top:12px">${icon("pin").replace("<svg", '<svg style="width:14px;height:14px;vertical-align:-2px"')} ${esc(cc.location)}</p>
        <p class="small muted">${icon("clock").replace("<svg", '<svg style="width:14px;height:14px;vertical-align:-2px"')} ${esc(cc.hours)}</p>
        ${signedIn ? `<p style="margin-top:12px"><a class="btn btn-soft btn-sm" href="#/book">Book a session</a></p>` : ""}
        ${verifiedLine(cc)}</div>
    </div>
    <p class="small muted" style="margin-top:18px">If your phone can't place calls from here, dial the number shown or use Copy.</p>`;
}

export function bindHelp(root) {
  $$("[data-copy]", root).forEach((b) => b.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(b.dataset.copy);
      toast(`Copied ${b.dataset.copy}`);
    } catch {
      toast(`Number: ${b.dataset.copy}`);
    }
  }));
}

export async function help(main, ctx) {
  main.innerHTML = helpBody(ctx.state.content, { lowMood: ctx.query.get("from") === "checkin", signedIn: ctx.state.me.role === "student" });
  bindHelp(main);
}

// =================================================================== P03-US04 Self-care cards
export async function resources(main, ctx) {
  const cards = ctx.state.content.resources;
  const topics = [...new Set(cards.map((c) => c.topic))];
  const topicIcon = { Sleep: "moon", "Study breaks": "coffee", "Staying connected": "users" };
  let filter = "All";
  main.innerHTML = `${pageHead("leaf", "Self-care cards", "Short, general tips for everyday wellbeing.")}
    <div class="filter-row" role="group" aria-label="Filter by topic">${["All", ...topics].map((t) => `<button class="chip" data-topic="${esc(t)}">${esc(t)}</button>`).join("")}</div>
    <div class="cards-grid" data-cards></div>
    <div class="footer-note">${icon("info")}<div class="small">These cards share general wellbeing tips. They are not medical advice. If you'd like to talk to someone, see <a href="#/help">Help</a> or <a href="#/book">book a session</a>.</div></div>`;
  const render = () => {
    $$("[data-topic]", main).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.topic === filter)));
    $("[data-cards]", main).innerHTML = cards.filter((c) => filter === "All" || c.topic === filter).map((c) => `
      <article class="card res-card"><div class="row" style="gap:8px">${icon(topicIcon[c.topic] || "leaf").replace("<svg", '<svg style="width:18px;height:18px;color:var(--primary)"')}<span class="topic">${esc(c.topic)}</span></div>
      <h3>${esc(c.title)}</h3><p>${esc(c.body)}</p></article>`).join("");
  };
  $$("[data-topic]", main).forEach((b) => b.addEventListener("click", () => { filter = b.dataset.topic; render(); }));
  render();
}

// =================================================================== P03-US14 Relax
export async function relax(main, ctx) {
  const r = ctx.state.content.relax;
  let schedule = [];
  try { schedule = await (await fetch(r.schedule)).json(); } catch { /* the circle just stays still */ }
  main.innerHTML = `${pageHead("wind", r.title, r.subtitle)}
    <div class="card relax">
      <p class="muted" style="max-width:520px">${esc(r.intro)}</p>
      <div class="breath-stage"><div class="breath-ring"></div><div class="breath-circle"></div><div class="breath-label" aria-live="polite">Ready</div></div>
      <div class="player"><button class="play-btn" aria-label="Play">${icon("play")}</button>
        <div class="progress" aria-hidden="true"><i></i></div><span class="small muted" data-time>0:00 / 3:00</span></div>
      <audio preload="auto" src="${esc(r.audio)}"></audio>
      <div data-done class="hidden stack center"><h2>${esc(r.done)}</h2></div>
      <a class="btn btn-ghost" href="#/home">${icon("home")} Back to Home</a>
    </div>`;
  const audio = $("audio", main), btn = $(".play-btn", main), circle = $(".breath-circle", main), label = $(".breath-label", main);
  const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  let raf;
  const tick = () => {
    const t = audio.currentTime, dur = audio.duration || 180;
    $(".progress > i", main).style.width = `${(t / dur) * 100}%`;
    $("[data-time]", main).textContent = `${fmt(t)} / ${fmt(dur)}`;
    const seg = schedule.find((s) => t >= s.start && t < s.end);
    let size = 42, text = "Relax";
    if (seg) {
      const p = (t - seg.start) / (seg.end - seg.start);
      if (seg.phase === "inhale") { size = 42 + 46 * p; text = "Breathe in"; }
      else if (seg.phase === "hold") { size = 88; text = "Hold"; }
      else if (seg.phase === "exhale") { size = 88 - 46 * p; text = "Breathe out"; }
      else text = seg.phase === "intro" ? "Get comfortable" : "Notice how you feel";
    }
    circle.style.width = `${size}%`;
    if (label.textContent !== text) label.textContent = text;
    if (!audio.paused) raf = requestAnimationFrame(tick);
  };
  btn.addEventListener("click", () => (audio.paused ? audio.play() : audio.pause()));
  audio.addEventListener("play", () => { btn.innerHTML = icon("pause"); btn.setAttribute("aria-label", "Pause"); $("[data-done]", main).classList.add("hidden"); tick(); });
  audio.addEventListener("pause", () => { btn.innerHTML = icon("play"); btn.setAttribute("aria-label", "Play"); cancelAnimationFrame(raf); });
  audio.addEventListener("ended", () => {
    label.textContent = "Done";
    circle.style.width = "42%";
    $(".progress > i", main).style.width = "100%";
    $("[data-time]", main).textContent = `${fmt(audio.duration)} / ${fmt(audio.duration)}`;
    $("[data-done]", main).classList.remove("hidden"); // US14: after it ends, a clear route back Home
    $("a[href='#/home']", main).classList.replace("btn-ghost", "btn-primary");
  });
  window.addEventListener("hashchange", () => audio.pause(), { once: true });
}

// =================================================================== P03-US12 Peer-test feedback
export async function feedback(main, ctx) {
  const tasks = ctx.state.content.peer_test_tasks;
  const rating = (name, label) => `<fieldset style="border:0;padding:0;margin:0"><legend style="font-weight:700;margin-bottom:8px">${esc(label)}</legend>
    <div class="filter-row" style="margin:0">${[1, 2, 3, 4, 5].map((n) => `<label class="chip"><input type="radio" name="${name}" value="${n}" style="accent-color:var(--primary)"> ${n}</label>`).join("")}</div>
    <div class="tiny muted" style="margin-top:4px">1 = not at all, 5 = very</div></fieldset>`;
  main.innerHTML = `${pageHead("message", "Peer testing feedback", "Help us check that MindMate feels safe and easy. Your answers are anonymous.")}
    <form class="card stack-lg" novalidate style="max-width:760px">
      <label class="field"><span>Tester label <span class="muted">(optional, e.g. "Tester 3" - please don't use your name)</span></span><input type="text" name="tester_label" maxlength="40"></label>
      <fieldset style="border:0;padding:0;margin:0"><legend style="font-weight:700;margin-bottom:8px">Which tasks did you complete?</legend>
        <div class="stack">${tasks.map((t) => `<label class="check"><input type="checkbox" name="tasks" value="${t.id}"><span>${esc(t.text)}</span></label>`).join("")}</div></fieldset>
      ${rating("felt_safe", "How safe and comfortable did the app feel?")}
      ${rating("easy_to_use", "How easy was it to use?")}
      <label class="field"><span>Did any wording sound clinical, like a diagnosis or medical advice? Where?</span><textarea name="clinical_wording" maxlength="1000"></textarea></label>
      <label class="field"><span>Any other comments?</span><textarea name="comments" maxlength="2000"></textarea></label>
      <p class="form-error" role="alert"></p>
      <div><button class="btn btn-primary" type="submit">Submit feedback</button></div>
    </form>`;
  const form = $("form", main);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    if (!fd.get("felt_safe") || !fd.get("easy_to_use")) { $(".form-error", main).textContent = "Please answer both rating questions."; return; }
    try {
      await api("/api/feedback", { method: "POST", body: {
        tester_label: fd.get("tester_label"), tasks_completed: fd.getAll("tasks"),
        felt_safe: Number(fd.get("felt_safe")), easy_to_use: Number(fd.get("easy_to_use")),
        clinical_wording: fd.get("clinical_wording"), comments: fd.get("comments"),
      } });
      main.innerHTML = `<div class="card center stack" style="max-width:520px;margin:30px auto"><h1>Thank you!</h1><p class="muted">Your feedback has been recorded anonymously.</p>
        <p><a class="btn btn-primary" href="#/">Back to MindMate</a></p></div>`;
    } catch (ex) { $(".form-error", main).textContent = ex.message; }
  });
  $$(".chip input", main).forEach((i) => i.addEventListener("change", () => {
    $$(`input[name=${i.name}]`, main).forEach((x) => x.parentElement.setAttribute("aria-pressed", String(x.checked)));
  }));
}
