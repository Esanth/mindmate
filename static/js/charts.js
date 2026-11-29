// Small dependency-free SVG charts. Labels are neutral: they describe scores, never conditions.
import { esc, fmtShort, parseLocal } from "./ui.js";

const DAY = 86400000;
const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

/** Line chart of individual check-ins over a date range (P03-US05). */
export function lineChart(checkins, { from, to, scale }) {
  const W = 680, H = 280, L = 92, R = 16, T = 14, B = 34;
  const x0 = startOfDay(from).getTime(), x1 = startOfDay(to).getTime() + DAY;
  const x = (t) => L + ((t - x0) / (x1 - x0)) * (W - L - R);
  const y = (s) => T + ((5 - s) / 4) * (H - T - B);
  const pts = checkins.map((c) => ({ t: parseLocal(c.created_at).getTime(), s: c.score, c }));
  let grid = "";
  for (let s = 1; s <= 5; s++) {
    const lbl = scale.find((m) => m.score === s)?.label ?? s;
    grid += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(s)}" y2="${y(s)}"/>
             <text class="lbl" x="${L - 10}" y="${y(s) + 4}" text-anchor="end">${s} · ${esc(lbl)}</text>`;
  }
  let xl = "";
  const days = Math.round((x1 - x0) / DAY);
  const step = days > 14 ? 5 : days > 7 ? 2 : 1;
  for (let i = 0; i < days; i += step) {
    const t = x0 + i * DAY + DAY / 2;
    xl += `<text class="lbl" x="${x(t)}" y="${H - 10}" text-anchor="middle">${esc(fmtShort(new Date(t)))}</text>`;
  }
  const path = pts.map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)},${y(p.s).toFixed(1)}`).join(" ");
  const area = pts.length
    ? `${path} L${x(pts[pts.length - 1].t).toFixed(1)},${y(1)} L${x(pts[0].t).toFixed(1)},${y(1)} Z`
    : "";
  const dots = pts
    .map((p) => `<circle class="pt" cx="${x(p.t).toFixed(1)}" cy="${y(p.s).toFixed(1)}" r="4.5"><title>${esc(
      new Date(p.t).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })
    )}: ${p.s} (${esc(scale.find((m) => m.score === p.s)?.label)})</title></circle>`)
    .join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Line chart of your mood scores over the last 30 days">
    <defs><linearGradient id="areaGrad" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#7a58c4" stop-opacity=".18"/><stop offset="1" stop-color="#7a58c4" stop-opacity="0"/></linearGradient></defs>
    ${grid}<line class="axis" x1="${L}" x2="${W - R}" y1="${y(1)}" y2="${y(1)}"/>${xl}
    <path class="area" d="${area}"/><path class="line" d="${path}"/>${dots}</svg>`;
}

/** Mini Mon–Sun chart of daily average scores for the dashboard. */
export function weekChart(checkins, today = new Date()) {
  const W = 420, H = 120, L = 14, R = 14, T = 14, B = 26;
  const monday = startOfDay(new Date(today.getTime() - ((today.getDay() + 6) % 7) * DAY));
  const names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const byDay = names.map(() => []);
  checkins.forEach((c) => {
    const d = Math.floor((startOfDay(parseLocal(c.created_at)) - monday) / DAY);
    if (d >= 0 && d < 7) byDay[d].push(c.score);
  });
  const avg = byDay.map((a) => (a.length ? a.reduce((s, v) => s + v, 0) / a.length : null));
  const x = (i) => L + (i * (W - L - R)) / 6;
  const y = (s) => T + ((5 - s) / 4) * (H - T - B);
  const pts = avg.map((v, i) => (v == null ? null : [x(i), y(v)])).filter(Boolean);
  const path = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
  const labels = names.map((n, i) => `<text class="lbl" x="${x(i)}" y="${H - 6}" text-anchor="middle">${n}</text>`).join("");
  const dots = avg.map((v, i) => v == null
    ? `<circle cx="${x(i)}" cy="${y(3)}" r="3" fill="#e3d8f3"/>`
    : `<circle class="pt" cx="${x(i)}" cy="${y(v)}" r="4"><title>${names[i]}: average ${v.toFixed(1)}</title></circle>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Your check-ins this week">
    <line class="axis" x1="${L}" x2="${W - R}" y1="${H - B + 4}" y2="${H - B + 4}"/>
    <path class="line" d="${path}"/>${dots}${labels}</svg>`;
}
