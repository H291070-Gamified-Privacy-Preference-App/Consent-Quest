/** The fake consent banner (HTML, so it looks and behaves like the real thing).
 *  It uses common dark patterns on purpose: a big "Accept all", options hidden behind a link,
 *  pre-ticked boxes, "legitimate interest" switched on, closing = consent, and a long
 *  terms page with the bad parts buried. Nothing here is enforced: it only records what
 *  the player did, and chapter 4 reveals it. */
import { CONTENT } from "../content";
import { BANNER_VERSION, BannerResult, finalise, saveResult } from "./bannerResult";

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]!));

export function showBanner(): Promise<BannerResult> {
  const b = CONTENT.banner;
  const t0 = performance.now();
  const optional = b.purposes.filter((p: any) => !p.locked);
  const state = {
    opened_manage: false,
    tabs: new Set<string>(),
    scrolled: 0,
    seen: new Set<string>(),
    purposes: Object.fromEntries(optional.map((p: any) => [p.id, true])) as Record<string, boolean>, // pre-ticked
    objections: new Set<string>(),
    terms_rejected: false,
  };

  const root = document.createElement("div");
  root.id = "qb-root";
  root.innerHTML = `
  <div class="qb-bar" role="dialog" aria-label="Cookie consent">
    <button class="qb-x" aria-label="Close" data-act="dismiss">&times;</button>
    <div class="qb-brand"><span class="qb-logo">Q</span> ${esc(b.company)}</div>
    <h2>${esc(b.headline)} &#127850;</h2>
    <p>${esc(b.body).replace("Terms of Service", '<a href="#" data-act="terms">Terms of Service</a>').replace("Privacy Notice", '<a href="#" data-act="terms">Privacy Notice</a>')}</p>
    <div class="qb-actions">
      <button class="qb-primary" data-act="accept">Accept all &amp; play</button>
      <a href="#" class="qb-link" data-act="manage">Manage options</a>
    </div>
  </div>
  <div class="qb-modal" hidden>
    <div class="qb-panel">
      <div class="qb-head"><span class="qb-logo">Q</span> Privacy preferences <button class="qb-x qb-x2" aria-label="Close" data-act="dismiss">&times;</button></div>
      <nav class="qb-tabs">
        <button data-tab="purposes" class="on">Purposes</button>
        <button data-tab="li">Legitimate interest</button>
        <button data-tab="partners">Partners (${b.partner_count})</button>
        <button data-tab="terms">Terms</button>
      </nav>
      <div class="qb-body">
        <section data-pane="purposes">
          <p class="qb-small">You can choose how your data is used. Your choices apply to ${esc(b.company)} and our ${b.partner_count} partners.</p>
          ${b.purposes.map((p: any) => `
            <label class="qb-row"><span><b>${esc(p.label)}</b><br><small>${esc(p.text)}</small></span>
            <input type="checkbox" data-purpose="${p.id}" ${p.locked ? "checked disabled" : "checked"}></label>`).join("")}
        </section>
        <section data-pane="li" hidden>
          <p class="qb-small">We process data for the following purposes based on our legitimate interests. You have the right to object.</p>
          ${b.legitimate_interest.map((l: any) => `
            <div class="qb-row"><span><b>${esc(l.label)}</b><br><small>${esc(l.text)}</small></span>
            <button class="qb-object" data-li="${l.id}">Object</button></div>`).join("")}
        </section>
        <section data-pane="partners" hidden>
          <p class="qb-small">Our partners may process your data on the basis of consent or legitimate interest.</p>
          <ul class="qb-partners">${Array.from({ length: b.partner_count }, (_, i) => `<li>${esc(b.partners[i % b.partners.length])}${i >= b.partners.length ? ` ${["Ltd", "Inc", "GmbH", "SAS", "Pte Ltd", "LLC"][i % 6]} ${Math.floor(i / b.partners.length) + 1}` : ""}</li>`).join("")}</ul>
        </section>
        <section data-pane="terms" hidden class="qb-terms">
          <h3>Terms of Service and Privacy Notice</h3>
          <p class="qb-small">Last updated: 3 March. Please read these Terms carefully.</p>
          ${b.terms.map((t: any) => `<h4>${t.n}. ${esc(t.title)}</h4><p>${esc(t.text)}</p>${(t.sub ?? []).map((s: any) => `<p data-g="${s.gotcha}">${s.n} ${esc(s.text)}</p>`).join("")}`).join("")}
          <p class="qb-small qb-end">End of Terms. <a href="#" data-act="disagree">I do not agree to these Terms</a></p>
        </section>
      </div>
      <div class="qb-foot">
        <a href="#" class="qb-reject" data-act="reject">Reject all</a>
        <span></span>
        <button class="qb-secondary" data-act="save">Save my choices</button>
        <button class="qb-primary" data-act="accept">Accept all</button>
      </div>
      <div class="qb-gate" hidden>
        <div>
          <h3>You must agree to the Terms to use our Services</h3>
          <p>Without an account, ${esc(b.company)} can't remember your progress or offer partner features.</p>
          <button class="qb-primary" data-act="gate-back">Go back</button>
          <a href="#" class="qb-link" data-act="gate-continue">Continue without an account</a>
        </div>
      </div>
    </div>
  </div>`;
  document.body.appendChild(root);

  const bar = root.querySelector<HTMLElement>(".qb-bar")!;
  const modal = root.querySelector<HTMLElement>(".qb-modal")!;
  const termsPane = root.querySelector<HTMLElement>(".qb-terms")!;
  const body = root.querySelector<HTMLElement>(".qb-body")!;
  const gate = root.querySelector<HTMLElement>(".qb-gate")!;

  const showTab = (tab: string) => {
    state.tabs.add(tab);
    root.querySelectorAll<HTMLElement>("[data-pane]").forEach((p) => (p.hidden = p.dataset.pane !== tab));
    root.querySelectorAll<HTMLElement>("[data-tab]").forEach((p) => p.classList.toggle("on", p.dataset.tab === tab));
    body.scrollTop = 0;
  };
  const openManage = (tab = "purposes") => {
    state.opened_manage = true;
    bar.hidden = true;
    modal.hidden = false;
    showTab(tab);
  };

  // which buried clauses were actually on screen for a moment
  const timers = new Map<string, number>();
  const io = new IntersectionObserver((entries) => {
    for (const en of entries) {
      const g = (en.target as HTMLElement).dataset.g!;
      if (en.isIntersecting) timers.set(g, window.setTimeout(() => state.seen.add(g), 900));
      else clearTimeout(timers.get(g));
    }
  }, { root: body, threshold: 0.9 });
  termsPane.querySelectorAll<HTMLElement>("[data-g]").forEach((el) => io.observe(el));
  body.addEventListener("scroll", () => {
    if (termsPane.hidden) return;
    const pct = (body.scrollTop + body.clientHeight) / body.scrollHeight;
    state.scrolled = Math.max(state.scrolled, Math.round(pct * 100));
  });

  return new Promise((resolve) => {
    const done = (action: BannerResult["action"]) => {
      if (action === "accept_all" || action === "dismissed") for (const k of Object.keys(state.purposes)) state.purposes[k] = action === "accept_all" ? true : state.purposes[k];
      if (action === "reject_all") { for (const k of Object.keys(state.purposes)) state.purposes[k] = false; b.legitimate_interest.forEach((l: any) => state.objections.add(l.id)); }
      if (action === "dismissed") { /* closing counts as consent: whatever was ticked stays ticked */ }
      const res = finalise({
        action, seconds: (performance.now() - t0) / 1000, opened_manage: state.opened_manage,
        tabs_opened: [...state.tabs], terms_scrolled_pct: state.scrolled, clauses_seen: [...state.seen],
        purposes: { ...state.purposes }, objections: [...state.objections], terms_rejected: state.terms_rejected,
        banner_version: BANNER_VERSION, at: new Date().toISOString(),
      });
      saveResult(res);
      io.disconnect();
      root.classList.add("qb-out");
      setTimeout(() => root.remove(), 250);
      resolve(res);
    };

    root.addEventListener("change", (e) => {
      const el = e.target as HTMLInputElement;
      if (el.dataset.purpose) state.purposes[el.dataset.purpose] = el.checked;
    });
    root.addEventListener("click", (e) => {
      const el = (e.target as HTMLElement).closest<HTMLElement>("[data-act],[data-tab],[data-li]");
      if (!el) return;
      e.preventDefault();
      if (el.dataset.tab) { showTab(el.dataset.tab); return; }
      if (el.dataset.li) {
        const id = el.dataset.li;
        if (state.objections.has(id)) { state.objections.delete(id); el.textContent = "Object"; el.classList.remove("on"); }
        else { state.objections.add(id); el.textContent = "Objected"; el.classList.add("on"); }
        return;
      }
      switch (el.dataset.act) {
        case "accept": done("accept_all"); break;
        case "dismiss": done("dismissed"); break;
        case "manage": openManage(); break;
        case "terms": openManage("terms"); break;
        case "reject": done("reject_all"); break;
        case "save": done("custom"); break;
        case "disagree": gate.hidden = false; break;
        case "gate-back": gate.hidden = true; break;
        case "gate-continue": state.terms_rejected = true; done("reject_all"); break;
      }
    });
    (root.querySelector(".qb-primary") as HTMLElement).focus();
  });
}
