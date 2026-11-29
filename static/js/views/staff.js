import { api } from "../api.js";
import { $, $$, esc, fmtDay, fmtDayLong, fmtShort, fmtTime, icon, modal, pageHead, parseLocal, statusBadge, timeRange, toast, ymd } from "../ui.js";

// =================================================================== P03-US09 Counsellor: My Bookings / schedule
export async function schedule(main, ctx) {
  const r = await api("/api/counsellor/schedule");
  let tab = ctx.query.get("tab") || (r.to_mark && !r.upcoming.length ? "past" : "upcoming");
  main.innerHTML = `${pageHead("calendar", "My Bookings", "Your upcoming sessions. You see only the date, time and the student's first name.")}
    <div class="tabs" role="tablist"><button role="tab" data-tab="upcoming">Upcoming (${r.upcoming.length})</button>
      <button role="tab" data-tab="past">Past Sessions ${r.to_mark ? `<span class="badge warn" style="margin-left:4px">${r.to_mark} to mark</span>` : ""}</button></div>
    <div data-table></div>
    <div class="row" style="margin-top:18px"><div class="notice" style="flex:1">${icon("info")}<div>Mark attendance after each session.</div></div></div>`;

  function render() {
    $$("[data-tab]", main).forEach((t) => t.setAttribute("aria-selected", String(t.dataset.tab === tab)));
    const rows = r[tab];
    if (!rows.length) {
      $("[data-table]", main).innerHTML = `<div class="card empty">${icon("calendar")}<p>${tab === "upcoming" ? "No upcoming bookings." : "No past sessions yet."}</p></div>`;
      return;
    }
    $("[data-table]", main).innerHTML = `<div class="table-wrap"><table>
      <thead><tr><th>Date</th><th>Time</th><th>Student</th><th>Status</th><th>Action</th></tr></thead>
      <tbody>${rows.map((b) => `<tr>
        <td>${esc(fmtDay(parseLocal(b.starts_at)))}</td><td>${esc(fmtTime(parseLocal(b.starts_at)))}</td>
        <td><b>${esc(b.student_first_name)}</b></td><td>${b.can_mark && b.status === "booked" ? `<span class="badge warn">To mark</span>` : statusBadge(b.status)}</td>
        <td>${b.can_mark
          ? `<div class="row" style="gap:6px;flex-wrap:nowrap"><button class="btn btn-sm ${b.status === "attended" ? "btn-primary" : "btn-ghost"}" data-mark="attended" data-id="${b.id}">Attended</button>
             <button class="btn btn-sm ${b.status === "no_show" ? "btn-primary" : "btn-ghost"}" data-mark="no_show" data-id="${b.id}">No-show</button></div>`
          : `<button class="btn btn-ghost btn-sm" disabled title="You can mark attendance once the session is over">Mark Attendance</button>`}</td></tr>`).join("")}
      </tbody></table></div>`;
    $$("[data-mark]", main).forEach((btn) => btn.addEventListener("click", async () => {
      try {
        await api(`/api/counsellor/bookings/${btn.dataset.id}/attendance`, { method: "POST", body: { status: btn.dataset.mark } });
        toast(btn.dataset.mark === "attended" ? "Marked as attended." : "Marked as no-show.");
        ctx.query.set("tab", tab);
        schedule(main, ctx);
      } catch (ex) { toast(ex.message, "bad"); }
    }));
  }
  $$("[data-tab]", main).forEach((t) => t.addEventListener("click", () => { tab = t.dataset.tab; render(); }));
  render();
}

// =================================================================== P03-US07 Counsellor: publish availability
export async function availability(main, ctx) {
  const r = await api("/api/counsellor/slots");
  const times = ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30", "17:00"];
  const tomorrow = new Date(Date.now() + 86400000);
  const byDate = {};
  r.slots.forEach((s) => (byDate[s.starts_at.slice(0, 10)] ||= []).push(s));
  main.innerHTML = `${pageHead("calplus", "Availability", "Publish the times students can book. Students see free slots for the next two weeks.")}
    <div class="two-col">
      <form class="card stack-lg" novalidate>
        <h2>Add slots</h2>
        <label class="field"><span>Date</span><input type="date" name="date" value="${ymd(tomorrow)}" min="${ymd(new Date())}"></label>
        <fieldset style="border:0;padding:0;margin:0"><legend style="font-weight:700;margin-bottom:8px">Start times</legend>
          <div class="time-grid">${times.map((t) => `<label><input type="checkbox" name="times" value="${t}">${t}</label>`).join("")}</div></fieldset>
        <div class="row" style="align-items:flex-end">
          <label class="field" style="flex:1;min-width:140px"><span>Length</span><select name="duration"><option value="30">30 min</option><option value="45">45 min</option><option value="50" selected>50 min</option><option value="60">60 min</option></select></label>
          <label class="field" style="flex:2;min-width:200px"><span>Location</span><input type="text" name="location" value="${esc(ctx.state.content.campus_counsellor.location)}" maxlength="80"></label>
        </div>
        <p class="form-error" role="alert"></p>
        <div><button class="btn btn-primary" type="submit">${icon("plus")} Publish slots</button></div>
      </form>
      <div class="card"><h2 style="margin-bottom:12px">Published slots</h2>
        ${Object.keys(byDate).length ? Object.entries(byDate).map(([d, list]) => `<div style="margin-bottom:14px"><b>${esc(fmtDayLong(parseLocal(d + "T00:00")))}</b>
          <div class="stack" style="margin-top:8px">${list.map((s) => `<div class="row" style="gap:8px"><span style="min-width:150px">${esc(timeRange(s.starts_at, s.ends_at))}</span>
            ${s.booked ? `<span class="badge lav">Booked</span>` : `<span class="badge ok">Free</span><button class="icon-btn" style="width:32px;height:32px" data-del="${s.id}" aria-label="Remove slot">${icon("trash")}</button>`}</div>`).join("")}</div></div>`).join("")
          : `<p class="muted">No upcoming slots published.</p>`}</div>
    </div>`;
  const form = $("form", main);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const body = { date: fd.get("date"), times: fd.getAll("times"), duration: Number(fd.get("duration")), location: fd.get("location") };
    if (!body.times.length) { $(".form-error", main).textContent = "Please choose at least one start time."; return; }
    try {
      const res = await api("/api/counsellor/slots", { method: "POST", body });
      const sk = res.skipped.length ? ` (${res.skipped.length} skipped: ${res.skipped.map((s) => `${s.time} ${s.reason}`).join(", ")})` : "";
      toast(`Published ${res.created.length} slot${res.created.length === 1 ? "" : "s"}${sk}.`);
      availability(main, ctx);
    } catch (ex) { $(".form-error", main).textContent = ex.message; }
  });
  $$("[data-del]", main).forEach((b) => b.addEventListener("click", async () => {
    if (!(await modal({ title: "Remove this slot?", bodyHtml: "<p>Students will no longer be able to book it.</p>", confirmText: "Remove", danger: true }))) return;
    try {
      await api(`/api/counsellor/slots/${b.dataset.del}`, { method: "DELETE" });
      toast("Slot removed.");
      availability(main, ctx);
    } catch (ex) { toast(ex.message, "bad"); }
  }));
}

// =================================================================== P03-US13 Coordinator: anonymous weekly summary
export async function summary(main, ctx) {
  const s = ctx.state.content.summary;
  const r = await api("/api/coordinator/summary");
  const max = Math.max(1, ...r.weeks.flatMap((w) => [w.checkins.value || 0, w.bookings.value || 0]));
  const cell = (c) => c.hidden
    ? `<span class="badge grey" title="Fewer than ${r.threshold}, hidden to protect privacy">Hidden (&lt;${r.threshold})</span>`
    : `<div class="bar-cell"><b style="min-width:2ch;text-align:right">${c.value}</b><span class="bar" style="width:${(c.value / max) * 120}px"></span></div>`;
  main.innerHTML = `${pageHead("chart", s.title, s.subtitle)}
    <div class="table-wrap"><table>
      <thead><tr><th>Week</th><th>Mood check-ins</th><th>Counselling bookings</th></tr></thead>
      <tbody>${[...r.weeks].reverse().map((w) => `<tr><td>${esc(fmtShort(parseLocal(w.week_start + "T00:00")))} – ${esc(fmtShort(parseLocal(w.week_end + "T00:00")))}</td>
        <td>${cell(w.checkins)}</td><td>${cell(w.bookings)}</td></tr>`).join("")}</tbody></table></div>
    <div class="notice" style="margin-top:18px">${icon("shield")}<div class="small">Only weekly totals are available. No names, roll numbers, mood scores or individual records are shown, and any week with fewer than ${r.threshold} is hidden. Bookings are counted by session week and exclude cancellations.</div></div>
    <div class="card" style="margin-top:18px"><div class="row"><div style="flex:1;min-width:220px"><h3>Reminder emails</h3>
      <p class="small muted">Reminders are sent automatically the day before each session. You can also run the job now.</p></div>
      <button class="btn btn-ghost" data-run>${icon("bell")} Run reminder job now</button></div></div>`;
  $("[data-run]", main).addEventListener("click", async () => {
    try {
      const res = await api("/api/coordinator/run-reminders", { method: "POST" });
      toast(`Reminder job finished: ${res.sent} sent.`);
    } catch (ex) { toast(ex.message, "bad"); }
  });
}

// =================================================================== P03-US12 Peer-testing summary
export async function peerFeedback(main, ctx) {
  const r = await api("/api/coordinator/feedback");
  main.innerHTML = `${pageHead("clipboard", "Peer testing summary", "Anonymous feedback from the five-person peer test (task script in docs/PEER_TEST_SCRIPT.md).")}
    <div class="stats">
      <div class="card stat"><span class="muted small">Testers</span><b>${r.count} / ${r.target}</b>
        <div class="meter"><i style="width:${Math.min(100, (r.count / r.target) * 100)}%"></i></div></div>
      <div class="card stat"><span class="muted small">Felt safe (avg of 5)</span><b>${r.avg_felt_safe ?? "–"}</b></div>
      <div class="card stat"><span class="muted small">Easy to use (avg of 5)</span><b>${r.avg_easy_to_use ?? "–"}</b></div>
      <div class="card stat"><span class="muted small">Clinical wording reports open</span><b>${r.clinical_reports.filter((c) => c.status === "open").length}</b></div>
    </div>
    <div class="two-col" style="margin-top:18px">
      <div class="card"><h3 style="margin-bottom:12px">Task completion</h3>
        ${Object.values(r.tasks).map((t) => `<div style="margin-bottom:10px"><div class="row small" style="justify-content:space-between"><span>${esc(t.text)}</span><b>${t.completed}/${r.count}</b></div>
          <div class="meter"><i style="width:${r.count ? (t.completed / r.count) * 100 : 0}%"></i></div></div>`).join("")}</div>
      <div class="card"><h3 style="margin-bottom:6px">Wording that felt clinical</h3><p class="small muted" style="margin-bottom:12px">Fix each one before the Sprint Review, then mark it fixed.</p>
        ${r.clinical_reports.length ? r.clinical_reports.map((c) => `<div class="list-item"><div style="flex:1;min-width:0"><p class="small" style="overflow-wrap:anywhere">${esc(c.text)}</p>
          <span class="tiny muted">${esc(c.tester || "Anonymous")}</span></div>
          <button class="btn btn-sm ${c.status === "fixed" ? "btn-soft" : "btn-ghost"}" data-fb="${c.id}" data-st="${c.status === "fixed" ? "open" : "fixed"}">${c.status === "fixed" ? icon("check") + " Fixed" : "Mark fixed"}</button></div>`).join("")
          : `<p class="muted small">None reported.</p>`}</div>
    </div>
    <div class="card" style="margin-top:18px"><h3 style="margin-bottom:12px">Comments</h3>
      ${r.comments.length ? r.comments.map((c) => `<div class="list-item"><p class="small" style="overflow-wrap:anywhere"><b>${esc(c.tester || "Anonymous")}:</b> ${esc(c.text)}</p></div>`).join("") : `<p class="muted small">No comments yet.</p>`}</div>`;
  $$("[data-fb]", main).forEach((b) => b.addEventListener("click", async () => {
    try {
      await api(`/api/coordinator/feedback/${b.dataset.fb}/status`, { method: "POST", body: { status: b.dataset.st } });
      peerFeedback(main, ctx);
    } catch (ex) { toast(ex.message, "bad"); }
  }));
}
