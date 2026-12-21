/* Scheme Saathi frontend: vanilla JS, no build step. All dynamic text uses textContent (no innerHTML). */
(() => {
  "use strict";

  const T = {
    en: {
      sub: "Your citizen service navigator",
      consent: "Save my profile so I can come back later (optional). If unticked, nothing is stored.",
      erase: "Erase my data", speak: "Read replies aloud", send: "Send", mic: "Speak",
      ph: "Tell me about yourself, e.g. “I am 22, an engineering student from Madhya Pradesh, family income ₹2.5 lakh”",
      examples: [
        "I am 22, engineering student, Madhya Pradesh, family income ₹2.5 lakh",
        "मैं 22 साल का इंजीनियरिंग छात्र हूँ, मध्य प्रदेश से। मुझे कौन सी योजनाएँ मिल सकती हैं?",
        "I am 65 years old, widow, BPL family, Bihar",
        "I am a farmer in Punjab with 2 acres of land, age 40",
        "I am a street vendor in Delhi, 35 years old, I have a bank account",
      ],
      greet: "Namaste! I am Scheme Saathi. Tell me about your situation in your own words (Hindi or English, typing or voice) and I will find schemes that may apply, check every rule against official sources, and prepare your document list. I never ask for Aadhaar numbers, OTPs or bank details.",
      demoNote: "Demo corpus: scheme records are illustrative and must be verified against the official source before real use. Guidance only; the department makes the final decision.",
      emptyH: "Your schemes will appear here", emptyP: "Describe your situation on the left. I will ask only for what is missing.",
      ready: "May apply", needs: "Need a detail", no: "Not eligible / not relevant",
      others: (n) => `Not eligible or not relevant (${n})`,
      criteria: "Criterion-by-criterion check", docs: "Documents you need", steps: "How to apply", sources: "Source & evidence",
      pass: "Meets", fail: "Does not meet", unknown: "Unknown: not told yet", conditional: "Meets on your info; verify at the office",
      verified: "Verified", recovered: "Re-verified from second source", needs_review: "Needs human review",
      authority: "Authority", checked: "last checked", effective: "in force since", grounded: "criteria with cited clause",
      portal: "Official portal", prepare: "Prepare application (draft)", remind: "Set reminders", reminded: "Reminders saved",
      reviewMsg: "The source for this scheme could not be verified. Please confirm with a Common Service Centre (CSC) helper before applying.",
      needMore: "Answer the questions in the chat to unlock the checklist for this scheme.",
      plan: "My plan", traceOpen: "Agent trace (how this answer was made)", traceClose: "Hide agent trace",
      draftH: "Review your draft", draftP: "Nothing has been submitted. These are the details that would be used and the steps to follow.",
      fieldsUsed: "Details used", approve: "I approve (simulated submit)", cancel: "Cancel", close: "Close",
      sim: "SIMULATED", simNote: "The MVP has no live portal access. Use the official portal link to really apply.",
      ref: "Reference", planH: "My plan", noPlan: "No reminders or applications yet.", remH: "Reminders", appH: "Applications",
      demo: "Demo controls: inject a failure", demoHelp: "Simulate a source problem for a scheme, then ask again. The Evidence agent should flag it and re-plan.",
      f_stale: "Stale source", f_unrecoverable: "Stale, no backup", f_conflict: "Sources conflict", f_clear: "Clear",
      faultSet: "Injected", err: "Something went wrong. Please try again.", erased: "Your data was erased.",
      micNo: "Voice input is not supported in this browser. Try Chrome or Edge.", listening: "Listening…", free: "Pays for itself in paperwork saved",
      yes: "Yes", benefit: "Benefit",
    },
    hi: {
      sub: "आपका नागरिक सेवा सहायक",
      consent: "मेरी प्रोफ़ाइल सहेजें ताकि मैं बाद में लौट सकूँ (वैकल्पिक)। अनचेक होने पर कुछ भी सहेजा नहीं जाता।",
      erase: "मेरा डेटा मिटाएँ", speak: "जवाब बोलकर सुनाएँ", send: "भेजें", mic: "बोलें",
      ph: "अपने बारे में बताइए, जैसे “मैं 22 साल का इंजीनियरिंग छात्र हूँ, मध्य प्रदेश से, पारिवारिक आय ₹2.5 लाख”",
      examples: [
        "मैं 22 साल का इंजीनियरिंग छात्र हूँ, मध्य प्रदेश से। मुझे कौन सी योजनाएँ मिल सकती हैं?",
        "I am 22, engineering student, Madhya Pradesh, family income ₹2.5 lakh",
        "मैं 65 साल की विधवा हूँ, बीपीएल परिवार, बिहार",
        "मैं पंजाब का किसान हूँ, 2 एकड़ जमीन है, उम्र 40 साल",
        "मैं दिल्ली में ठेला लगाता हूँ, 35 साल का, बैंक खाता है",
      ],
      greet: "नमस्ते! मैं स्कीम साथी हूँ। अपनी स्थिति अपने शब्दों में बताइए (हिंदी या अंग्रेज़ी, लिखकर या बोलकर)। मैं लागू हो सकने वाली योजनाएँ खोजूँगा, हर नियम आधिकारिक स्रोत से जाँचूँगा और दस्तावेज़ों की सूची तैयार करूँगा। मैं आधार नंबर, OTP या बैंक विवरण कभी नहीं माँगता।",
      demoNote: "डेमो डेटा: योजनाओं के रिकॉर्ड उदाहरण हेतु हैं; असली उपयोग से पहले आधिकारिक स्रोत से सत्यापित करें। यह केवल मार्गदर्शन है; अंतिम निर्णय विभाग का होता है।",
      emptyH: "आपकी योजनाएँ यहाँ दिखेंगी", emptyP: "बाईं ओर अपनी स्थिति बताइए। मैं केवल वही पूछूँगा जो कम है।",
      ready: "लागू हो सकती हैं", needs: "एक जानकारी चाहिए", no: "पात्र नहीं / प्रासंगिक नहीं",
      others: (n) => `पात्र नहीं या प्रासंगिक नहीं (${n})`,
      criteria: "मानदंड-दर-मानदंड जाँच", docs: "ज़रूरी दस्तावेज़", steps: "आवेदन कैसे करें", sources: "स्रोत और प्रमाण",
      pass: "पूरा करते हैं", fail: "पूरा नहीं करते", unknown: "अज्ञात: अभी बताया नहीं", conditional: "आपकी जानकारी से पूरा; कार्यालय में सत्यापन होगा",
      verified: "सत्यापित", recovered: "दूसरे स्रोत से पुनः सत्यापित", needs_review: "मानव समीक्षा ज़रूरी",
      authority: "प्राधिकरण", checked: "अंतिम जाँच", effective: "लागू तिथि", grounded: "मानदंड स्रोत उद्धरण सहित",
      portal: "आधिकारिक पोर्टल", prepare: "आवेदन तैयार करें (ड्राफ्ट)", remind: "रिमाइंडर लगाएँ", reminded: "रिमाइंडर सहेजे गए",
      reviewMsg: "इस योजना का स्रोत सत्यापित नहीं हो सका। आवेदन से पहले कॉमन सर्विस सेंटर (CSC) सहायक से पुष्टि कर लें।",
      needMore: "इस योजना की चेकलिस्ट के लिए चैट में पूछे गए सवालों के जवाब दें।",
      plan: "मेरी योजना", traceOpen: "एजेंट ट्रेस (यह जवाब कैसे बना)", traceClose: "एजेंट ट्रेस छिपाएँ",
      draftH: "अपना ड्राफ्ट देखें", draftP: "अभी कुछ जमा नहीं हुआ है। ये वे विवरण हैं जो उपयोग होंगे और आगे के कदम।",
      fieldsUsed: "उपयोग किए गए विवरण", approve: "मैं मंज़ूरी देता/देती हूँ (नकली जमा)", cancel: "रद्द करें", close: "बंद करें",
      sim: "सिमुलेटेड", simNote: "MVP की असली पोर्टल तक पहुँच नहीं है। वास्तव में आवेदन के लिए आधिकारिक पोर्टल का उपयोग करें।",
      ref: "संदर्भ", planH: "मेरी योजना", noPlan: "अभी कोई रिमाइंडर या आवेदन नहीं।", remH: "रिमाइंडर", appH: "आवेदन",
      demo: "डेमो नियंत्रण: विफलता डालें", demoHelp: "किसी योजना के स्रोत में समस्या डालें, फिर दोबारा पूछें। एविडेंस एजेंट को इसे पकड़कर दोबारा योजना बनानी चाहिए।",
      f_stale: "पुराना स्रोत", f_unrecoverable: "पुराना, कोई विकल्प नहीं", f_conflict: "स्रोत आपस में भिन्न", f_clear: "हटाएँ",
      faultSet: "डाला गया", err: "कुछ गड़बड़ हुई। कृपया फिर से कोशिश करें।", erased: "आपका डेटा मिटा दिया गया।",
      micNo: "इस ब्राउज़र में वॉइस इनपुट समर्थित नहीं है। Chrome या Edge आज़माएँ।", listening: "सुन रहा हूँ…", free: "",
      yes: "हाँ", benefit: "लाभ",
    },
  };

  const state = { sid: null, lang: "en", data: null, faults: {}, busy: false, open: new Set(), plan: { reminders: [], apps: [] } };
  const $ = (id) => document.getElementById(id);
  const t = (k) => T[state.lang][k];

  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    return el;
  }

  async function api(path, body, method) {
    const res = await fetch("/api" + path, {
      method: method || (body ? "POST" : "GET"),
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) {
      let msg = res.statusText;
      try { msg = (await res.json()).detail || msg; } catch (_) {}
      const e = new Error(msg); e.status = res.status; throw e;
    }
    return res.json();
  }

  /* ------------------------------------------------------------ static text */
  function applyStatic() {
    document.documentElement.lang = state.lang;
    $("t-sub").textContent = t("sub");
    $("t-consent").textContent = t("consent");
    $("btn-erase").textContent = t("erase");
    $("t-speak").textContent = t("speak");
    $("btn-send").textContent = t("send");
    $("btn-mic").title = t("mic");
    $("msg").placeholder = t("ph");
    $("demo-note").textContent = t("demoNote");
    $("btn-plan").textContent = t("plan");
    $("t-demo").textContent = t("demo");
    $("t-demo-help").textContent = t("demoHelp");
    document.querySelectorAll("[data-fault]").forEach((b) => (b.textContent = t("f_" + b.dataset.fault)));
    document.querySelectorAll(".seg button").forEach((b) => b.classList.toggle("on", b.dataset.lang === state.lang));
    const ex = $("examples");
    ex.replaceChildren(...t("examples").slice(0, 4).map((s) => h("button", { type: "button", class: "chip", onclick: () => send(s) }, s)));
    updateTraceToggle();
  }

  /* ------------------------------------------------------------ chat */
  function addMsg(text, cls) {
    const m = h("div", { class: "m " + cls }, text);
    $("log").append(m);
    $("log").scrollTop = $("log").scrollHeight;
    return m;
  }

  function addBotReply(data) {
    (data.warnings || []).forEach((w) => addMsg(w, "warn"));
    const parts = data.reply.split("\n\n");
    // warnings are repeated at the top of reply text; drop them from the bubble
    const body = parts.filter((p) => !(data.warnings || []).includes(p)).join("\n\n");
    if (body) addMsg(body, "bot");
    if (document.getElementById("speak").checked && "speechSynthesis" in window) {
      const u = new SpeechSynthesisUtterance(body);
      u.lang = state.lang === "hi" ? "hi-IN" : "en-IN";
      speechSynthesis.cancel(); speechSynthesis.speak(u);
    }
  }

  async function send(text) {
    text = (text || "").trim();
    if (!text || state.busy) return;
    state.busy = true; $("btn-send").disabled = true;
    addMsg(text, "me");
    $("msg").value = "";
    const typing = addMsg("", "bot"); typing.append(h("span", { class: "typing" }, h("i"), h("i"), h("i")));
    try {
      const data = await api("/chat", { session_id: state.sid, message: text, lang: state.lang });
      typing.remove();
      state.data = data;
      addBotReply(data);
      render();
    } catch (e) {
      typing.remove();
      addMsg(t("err") + (e.message ? " (" + e.message + ")" : ""), "warn");
    } finally {
      state.busy = false; $("btn-send").disabled = false; $("msg").focus();
    }
  }

  async function refreshInLang() {
    if (!state.data) return;
    try {
      const data = await api("/chat", { session_id: state.sid, message: "", lang: state.lang, refresh: true });
      state.data = data; render();
    } catch (_) {}
  }

  /* ------------------------------------------------------------ results */
  function critIcon(s) { return { pass: "✓", fail: "✕", unknown: "?", conditional: "◐" }[s]; }

  function renderCard(c) {
    const lang = state.lang;
    const open = state.open.has(c.id);
    const card = h("article", { class: "card" + (open ? " open" : ""), id: "card-" + c.id });
    const head = h("header", { tabindex: 0, role: "button", "aria-expanded": String(open),
      onclick: () => toggle(c.id), onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(c.id); } } },
      h("div", {}, h("h3", {}, lang === "hi" ? c.name_hi : c.name),
        h("div", { class: "meta" }, c.authority + " · " + (c.state ? c.state : "India"))),
      h("span", { class: "badge " + c.overall }, c.status_label));
    card.append(head, h("p", { class: "benefit" }, c.benefit));

    const body = h("div", { class: "body" });
    if (c.evidence && c.evidence.status === "needs_review") {
      body.append(h("div", { class: "review" }, "⚠ " + t("reviewMsg"), ...c.evidence.notes.map((n) => h("div", {}, n))));
    }
    body.append(h("div", { class: "sec" }, t("criteria")));
    c.criteria.forEach((cr) => {
      body.append(h("div", { class: "crit" },
        h("span", { class: "ic " + cr.status, title: t(cr.status) }, critIcon(cr.status)),
        h("div", {},
          h("div", { class: "lab" }, lang === "hi" ? cr.label_hi : cr.label_en, " ", h("span", { class: "meta" }, "· " + t(cr.status))),
          h("div", { class: "clause" }, "“" + cr.clause + "”"),
          cr.status === "conditional" && cr.verify_note ? h("div", { class: "note" }, "ℹ " + cr.verify_note) : null)));
    });

    const ev = c.evidence;
    const src = c.source;
    body.append(h("div", { class: "sec" }, t("sources")),
      h("div", { class: "src" },
        h("div", {}, t("authority") + ": " + c.authority,
          ev ? h("span", { class: "ev " + ev.status }, t(ev.status)) : null),
        h("div", {}, h("a", { href: src.url, target: "_blank", rel: "noopener noreferrer" }, src.url)),
        h("div", { class: "meta" }, `${t("effective")} ${c.effective_date} · ${t("checked")} ${src.last_checked}` + (ev ? ` · ${ev.grounded} ${t("grounded")}` : "")),
        ev && ev.steps.length ? h("ul", { class: "list" }, ev.steps.map((s) => h("li", {}, h("small", {}, s)))) : null));

    if (c.checklist && c.checklist.length) {
      body.append(h("div", { class: "sec" }, t("docs")),
        h("ul", { class: "list" }, c.checklist.map((d) => h("li", {}, d.name, h("br"), h("small", {}, "→ " + d.where)))));
      body.append(h("div", { class: "sec" }, t("steps")),
        h("ol", { class: "list" }, c.apply.steps.map((s) => h("li", {}, s))));
    } else if (c.overall === "needs_info") {
      body.append(h("p", { class: "muted" }, t("needMore")));
    }

    const actions = h("div", { class: "actions" });
    const ready = (c.overall === "eligible" || c.overall === "conditional") && !(ev && ev.status === "needs_review");
    if (ready) {
      actions.append(h("button", { class: "btn", type: "button", onclick: () => prepare(c) }, t("prepare")),
        h("button", { class: "btn ghost", type: "button", onclick: (e) => remind(c, e.currentTarget) }, t("remind")));
    }
    actions.append(h("a", { class: "btn ghost", href: c.apply.url, target: "_blank", rel: "noopener noreferrer" }, t("portal") + " ↗"));
    body.append(actions);
    card.append(body);
    return card;
  }

  function toggle(id) {
    state.open.has(id) ? state.open.delete(id) : state.open.add(id);
    const el = $("card-" + id);
    if (el) { el.classList.toggle("open", state.open.has(id)); el.querySelector("header").setAttribute("aria-expanded", String(state.open.has(id))); }
  }

  function render() {
    const d = state.data;
    if (!d) {
      $("profile").replaceChildren(); $("summary").replaceChildren();
      $("cards").replaceChildren(h("div", { class: "empty" }, h("h2", {}, t("emptyH")), h("p", {}, t("emptyP"))));
      $("others").hidden = true; return;
    }
    $("profile").replaceChildren(...d.profile.map((p) => h("span", { class: "tag" }, h("b", {}, p.label), String(p.value))));
    const c = d.counts;
    $("summary").replaceChildren(
      h("div", { class: "stat g" }, h("strong", {}, String(c.ready_total)), h("span", {}, t("ready"))),
      h("div", { class: "stat s" }, h("strong", {}, String(c.needs_info)), h("span", {}, t("needs"))),
      h("div", { class: "stat" }, h("strong", {}, String(d.other_schemes.length)), h("span", {}, t("no"))));
    // auto-open the top card the first time
    if (d.schemes.length && !state.autoOpened) { state.open.add(d.schemes[0].id); state.autoOpened = true; }
    $("cards").replaceChildren(...d.schemes.map(renderCard));
    $("others").hidden = d.other_schemes.length === 0;
    $("t-others").textContent = T[state.lang].others(d.other_schemes.length);
    $("cards-other").replaceChildren(...d.other_schemes.map(renderCard));
    renderTrace(d.trace);
    $("consent").checked = !!d.consent;
  }

  function renderTrace(tr) {
    $("trace").replaceChildren(...tr.map((s) =>
      h("li", {}, h("span", { class: "ag " + s.agent }, s.agent),
        h("span", {}, h("code", {}, s.action), s.detail ? " " + s.detail : "", s.ms != null && s.ms > 0 ? ` (${s.ms} ms)` : ""))));
    updateTraceToggle();
  }
  function updateTraceToggle() {
    const open = $("trace-drawer").classList.contains("open");
    $("trace-toggle").textContent = (open ? "▾ " + t("traceClose") : "▸ " + t("traceOpen")) + (state.data ? ` · ${state.data.trace.length}` : "");
  }

  /* ------------------------------------------------------------ actions */
  async function prepare(c) {
    try {
      const r = await api("/application/prepare", { session_id: state.sid, scheme_id: c.id });
      const a = r.application;
      const dlg = $("dlg");
      const used = Object.entries(a.payload.profile_fields_used).map(([k, v]) => h("li", {}, `${k}: ${typeof v === "boolean" ? (v ? t("yes") : "No") : v}`));
      dlg.replaceChildren(
        h("h2", {}, t("draftH")), h("p", { class: "muted" }, t("draftP")), h("strong", {}, r.scheme),
        h("div", { class: "sec" }, t("fieldsUsed")), h("ul", { class: "list" }, used),
        h("div", { class: "sec" }, t("docs")), h("ul", { class: "list" }, a.payload.documents.map((x) => h("li", {}, x))),
        h("div", { class: "actions" },
          h("button", { class: "btn", type: "button", onclick: () => decide(a.id, true) }, t("approve")),
          h("button", { class: "btn ghost", type: "button", onclick: () => decide(a.id, false) }, t("cancel")),
          h("a", { class: "btn ghost", href: r.apply_url, target: "_blank", rel: "noopener noreferrer" }, t("portal") + " ↗")));
      dlg.showModal();
    } catch (e) { addMsg(e.message, "warn"); }
  }

  async function decide(appId, approve) {
    try {
      const r = await api("/application/decide", { session_id: state.sid, application_id: appId, approve });
      $("dlg").replaceChildren(
        h("h2", {}, approve ? t("ref") + ": " + r.application.ref : t("cancel")), h("span", { class: "sim" }, t("sim")),
        h("p", { class: "muted" }, t("simNote")),
        h("ul", { class: "tl" }, r.timeline.map((s) => h("li", { class: s.done ? "done" : "" }, s.label))),
        h("div", { class: "actions" }, h("button", { class: "btn", type: "button", onclick: () => $("dlg").close() }, t("close"))));
    } catch (e) { $("dlg").close(); addMsg(e.message, "warn"); }
  }

  async function remind(c, btn) {
    for (const r of c.reminders || []) await api("/reminders", { session_id: state.sid, scheme_id: c.id, due: r.due, text: r.text });
    btn.textContent = "✓ " + t("reminded"); btn.disabled = true;
  }

  async function showPlan() {
    const [rem, apps] = await Promise.all([api("/reminders/" + state.sid), api("/applications/" + state.sid)]);
    const dlg = $("dlg");
    const kids = [h("h2", {}, t("planH"))];
    if (!rem.length && !apps.length) kids.push(h("p", { class: "muted" }, t("noPlan")));
    if (rem.length) {
      kids.push(h("div", { class: "sec" }, t("remH")),
        h("ul", { class: "list" }, rem.map((r) => h("li", {},
          h("label", {}, h("input", { type: "checkbox", checked: !!r.done, onchange: (e) => api(`/reminders/${r.id}/toggle?done=${e.target.checked}`, {}) }), " ", r.due + " · " + r.text)))));
    }
    if (apps.length) {
      kids.push(h("div", { class: "sec" }, t("appH")));
      apps.forEach((a) => kids.push(h("div", {}, h("strong", {}, a.scheme), " ", a.ref ? h("span", { class: "sim" }, a.ref + " · " + t("sim")) : h("span", { class: "meta" }, a.status)),
        h("ul", { class: "tl" }, a.timeline.map((s) => h("li", { class: s.done ? "done" : "" }, s.label)))));
    }
    kids.push(h("div", { class: "actions" }, h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, t("close"))));
    dlg.replaceChildren(...kids); dlg.showModal();
  }

  /* ------------------------------------------------------------ voice */
  let rec = null;
  function mic() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { addMsg(t("micNo"), "warn"); return; }
    if (rec) { rec.stop(); return; }
    rec = new SR();
    rec.lang = state.lang === "hi" ? "hi-IN" : "en-IN";
    rec.interimResults = true; rec.continuous = false;
    $("btn-mic").classList.add("rec"); $("msg").placeholder = t("listening");
    rec.onresult = (e) => { $("msg").value = Array.from(e.results).map((r) => r[0].transcript).join(" "); };
    rec.onend = () => {
      $("btn-mic").classList.remove("rec"); $("msg").placeholder = t("ph"); rec = null;
      const v = $("msg").value.trim(); if (v) send(v);
    };
    rec.onerror = () => { try { rec.stop(); } catch (_) {} };
    rec.start();
  }

  /* ------------------------------------------------------------ demo faults */
  async function loadSchemesForDemo() {
    const list = await api("/schemes");
    $("demo-scheme").replaceChildren(...list.map((s) => h("option", { value: s.id }, s.name)));
  }
  async function fault(kind) {
    const scheme_id = $("demo-scheme").value;
    await api("/demo/fault", { scheme_id, kind });
    // re-evaluate with the current profile, without consuming a clarifying question
    await refreshInLang();
  }

  /* ------------------------------------------------------------ boot */
  async function boot() {
    applyStatic(); render();
    const s = await api("/session", { lang: state.lang });
    state.sid = s.session_id;
    addMsg(t("greet"), "bot");
    await loadSchemesForDemo();
    $("composer").addEventListener("submit", (e) => { e.preventDefault(); send($("msg").value); });
    $("msg").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send($("msg").value); } });
    $("btn-mic").addEventListener("click", mic);
    $("btn-plan").addEventListener("click", () => showPlan().catch((e) => addMsg(e.message, "warn")));
    $("trace-toggle").addEventListener("click", () => { $("trace-drawer").classList.toggle("open"); updateTraceToggle(); });
    document.querySelectorAll("[data-fault]").forEach((b) => b.addEventListener("click", () => fault(b.dataset.fault)));
    document.querySelectorAll(".seg button").forEach((b) => b.addEventListener("click", async () => {
      state.lang = b.dataset.lang; applyStatic(); render(); await refreshInLang();
    }));
    $("consent").addEventListener("change", (e) => api("/consent", { session_id: state.sid, consent: e.target.checked }));
    $("btn-erase").addEventListener("click", async () => {
      await api("/session/" + state.sid, null, "DELETE");
      state.data = null; state.open.clear(); state.autoOpened = false;
      const s2 = await api("/session", { lang: state.lang });
      state.sid = s2.session_id; $("consent").checked = false;
      $("log").replaceChildren(); addMsg(t("erased"), "warn"); addMsg(t("greet"), "bot"); render();
    });
  }
  boot().catch((e) => { document.body.prepend(h("div", { class: "banner" }, "Could not start: " + e.message)); });
})();
