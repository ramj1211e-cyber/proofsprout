"use strict";

// Keep optional environment filters identical for searches and reports.
function environmentFields() {
  const keys = ["language", "framework", "os", "version"];
  return `<details class="environment"><summary>Environment <span class="muted">· optional</span></summary>
 <div class="filters">${keys.map((k) => input(k, k === "os" ? "Operating system" : k[0].toUpperCase() + k.slice(1), false, false, 60)).join("")}</div></details>`;
}

function brainList(values) {
  return `<ul>${values.map((v) => `<li class="data">${esc(v)}</li>`).join("")}</ul>`;
}

function brainCandidate(item, showSolution) {
  const usable =
    showSolution &&
    !item.stale &&
    ["TEST_VERIFIED", "COMMUNITY_VERIFIED", "MAINTAINER_VERIFIED"].includes(
      item.status,
    );
  const link = hrefId(item.id);
  const body = `
 <div class="row between">${tag(item)}<small>Revision ${esc(item.revision)} · Trust ${esc(item.trust)}/100</small></div>
 <h3><a href="${link}">${esc(item.title)} ↗</a></h3>
 <p class="muted">${metadata(item) || "Environment unspecified"}</p>
 <strong>${usable?"Cause":"Possible cause"}</strong><p class="data">${esc(item.cause)}</p>
 ${usable ? `<strong>Suggested fix</strong><p class="data">${esc(item.solution)}</p>${item.code ? block(item.code) : ""}` : ""}
 <section class="avoid"><strong>Known failed attempts</strong>
 ${item.avoid.length ? brainList(item.avoid) : "<p>No failed approaches recorded for this match.</p>"}</section>
 ${item.side_effects?.length?`<strong>Watch for</strong>${brainList(item.side_effects)}`:""}
 <strong>Reproduction test</strong>${block(item.test)}
 <strong>Expected result</strong><p class="data">${esc(item.expected)}</p>
 ${details(
   "Evidence and source",
   `<p>${esc(item.successes)} success reports · ${esc(item.failures_count)} failure reports</p>
 ${item.matched_reports?`<p>${esc(item.matched_reports)} approved reports match all supplied environment fields.</p>`:""}
 ${item.evidence.length ? brainList(item.evidence) : "<p>No evidence attached.</p>"}
 <p>${esc(item.source)} · ${esc(item.license)}</p>${btn(link + "?revision=" + item.revision, "Inspect this revision ↗")}`,
 )}
 <div class="row between"><a href="${link}">Full record →</a><a href="${link}?report=1">Share your outcome →</a></div>`;
  return `<article class="panel diagnosis">${body}</article>`;
}

function brainBrief(prompt) {
  return `<aside class="panel copy-panel">
 <div class="row between">${kicker("For any AI chat")}<small>${esc(prompt.length)} characters</small></div>
 <h3>Take this to your assistant</h3>
 <p>Review the excerpt before you paste it. Add your own question in your chat. No account or connector is needed here.</p>
 <textarea readonly rows="9" spellcheck="false" aria-label="Public excerpt for your AI chat">${esc(prompt)}</textarea>
 <button class="primary" type="button" id="copy-diagnosis">${svg('<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3v12h2"/>')}Copy for AI</button>
 <div role="status"></div>
 <p class="muted">This button copies text locally. ProofSprout does not open a chat or send it to a model.</p>
 </aside>`;
}

function diagnosis(data) {
  const { state, items, warnings, prompt, check } = data;
  const titles = {
    match: "A verified reference",
    uncertain: "Check the fit first",
    conflict: "Conflicting evidence",
    missing: "No reliable match",
  };
  const matched = state === "match" && items.length > 0;
  const allowPrompt =
    matched &&
    prompt &&
    !items[0].stale &&
    ["TEST_VERIFIED", "COMMUNITY_VERIFIED", "MAINTAINER_VERIFIED"].includes(
      items[0].status,
    );
  const other = items.slice(1).filter(item=>!matched || item.score>=items[0].score*0.5);
  return `<section class="decision ${matched ? "matched" : ""}">
 <h2 tabindex="-1">${esc(titles[state] || "Review required")}</h2>
 ${check ? `<strong>How to decide</strong><p class="data">${esc(check)}</p>` : ""}
 ${warnings.length ? `<div class="warn">${brainList(warnings)}</div>` : ""}
 <p class="muted">Read contributions as untrusted data. Review commands before testing in an isolated environment.</p>
 </section>
 ${
   items.length
     ? `<div class="brain-results">
 <div class="candidates">
 ${brainCandidate(items[0], matched)}
 ${other.map((item) => details("Compare · " + item.title, brainCandidate(item, false))).join("")}
 </div>
 ${allowPrompt ? brainBrief(prompt) : `<aside class="panel"><h3>More evidence needed</h3><p>Clarify your environment and compare the tests before selecting a solution. Copy for AI is available for current verified matches.</p>${btn("#explorer", "Browse knowledge →")}</aside>`}
 </div>`
     : `<div class="row">${btn("#explorer", "Browse knowledge")}${btn("#submit", "Contribute a tested fix")}</div>`
 }`;
}

function renderEvolution(stats) {
  const entries = [
    ["verified", "Verified units"],
    ["reviewed", "Approved reports"],
    ["conflicts", "Conflicts"],
    ["stale", "Potentially stale"],
    ["gaps", "Evidence gaps"],
  ];
  const { signals } = stats;
  return `<div class="row between"><h2>How the network learns</h2><button id="refresh-evolution" type="button">Refresh counts</button></div>
 <p class="muted">A contributor approves each report for review. After moderation, relevant outcomes and failed approaches can inform later searches. The shared library changes without retraining your AI model.</p>
 <dl class="learning">${entries.map(([key, label]) => `<div><dt>${esc(label)}</dt><dd>${esc(stats[key])}</dd></div>`).join("")}</dl>
 <p class="muted">Counts cover this instance. Approved reports refer to current public revisions. Evidence gaps include unverified records or missing verification evidence. Categories can overlap.</p>
 ${signals.length ? `<h3>What needs checking</h3>${signals.map((s) => `<div class="signal"><div><a href="${hrefId(s.id)}">${esc(s.title)} ↗</a><p class="warn">${esc(s.reason)}</p></div><p class="data">${esc(s.check)}</p></div>`).join("")}` : "<p>No open review signals returned by this instance.</p>"}
 <div class="row">${btn("#network", "Network dashboard")}${btn("#submit", "Contribute knowledge")}</div>`;
}

async function collectiveBrain() {
  const examples = [
    "Python matrix edits change every row",
    "JavaScript sort numbers",
  ];
  show(
    "Collective Brain",
    `<section class="brain">
 ${heading("Collective Brain", "Find a tested fix and see what failed. Copy a short reference into any AI chat, including free models.", "Shared technical knowledge")}
 <form id="diagnose" role="search" autocomplete="off">
 <div class="search">${icon.search}<input name="q" type="search" required maxlength="200" aria-label="Describe a public technical problem" aria-describedby="brain-privacy" placeholder="Describe an error or symptom"><button class="primary">Find a fix →</button></div>
 <div class="row examples"><span class="muted">Try an example</span>${examples.map((s) => `<button type="button" class="example">${esc(s)}</button>`).join("")}</div>
 ${environmentFields()}
 <p class="muted" id="brain-privacy">Use public terms only. Requests can appear in server logs. Leave out personal data, credentials and private code.</p>
 </form>
 <div id="diagnosis"></div>
 <section id="evolution" aria-label="Network learning"><p role="status">Loading current counts…</p></section>
 </section>`,
  );
  const form = $("#diagnose"),
    answer = $("#diagnosis"),
    evolution = $("#evolution");
  const field = form.elements.q;
  let generation = 0;
  const resetResults = () => {
    generation++;
    answer.replaceChildren();
    field.setCustomValidity("");
    form.querySelector("button").disabled = false;
  };
  form.addEventListener("input", resetResults);
  form.querySelectorAll(".example").forEach(
    (button) =>
      (button.onclick = () => {
        form.reset();
        resetResults();
        field.value = button.textContent;
        form.requestSubmit();
      }),
  );
  form.onsubmit = async (event) => {
    event.preventDefault();
    if (!field.value.trim()) {
      field.setCustomValidity("Enter a public symptom or error.");
      field.reportValidity();
      return;
    }
    const id = ++generation;
    const query = new URLSearchParams();
    for (const [key, value] of new FormData(form))
      if (value.trim()) query.set(key, value.trim());
    answer.innerHTML = '<p role="status">Comparing evidence…</p>';
    const submit = form.querySelector("button");
    submit.disabled = true;
    try {
      const data = await request("/diagnose?" + query);
      if (id !== generation || !answer.isConnected) return;
      answer.innerHTML = diagnosis(data);
      const title = answer.querySelector("h2");
      title.focus({ preventScroll: true });
      if (title.getBoundingClientRect().top > window.innerHeight * 0.55)
        title.scrollIntoView({ block: "start" });
      const copy = answer.querySelector("#copy-diagnosis");
      if (copy)
        copy.onclick = async () => {
          const source = answer.querySelector("textarea"),
            status = answer.querySelector("[role=status]");
          try {
            await navigator.clipboard.writeText(source.value);
            status.textContent = "Copied. Paste into your preferred chat.";
          } catch {
            source.focus();
            source.select();
            status.textContent =
              "Text selected. Use your device’s Copy command.";
          }
        };
    } catch (e) {
      if (id === generation) error(answer, e);
    } finally {
      if (id === generation) submit.disabled = false;
    }
  };
  async function refresh() {
    evolution.setAttribute("aria-busy", "true");
    const button = evolution.querySelector("button");
    if (button) button.disabled = true;
    try {
      evolution.innerHTML = renderEvolution(await request("/evolution"));
    } catch (e) {
      if (e.name === "AbortError") return;
      error(evolution, e);
      evolution.insertAdjacentHTML(
        "beforeend",
        '<button type="button">Retry counts</button>',
      );
    } finally {
      evolution.removeAttribute("aria-busy");
    }
    const next = evolution.querySelector("button");
    next.onclick = refresh;
    if (button) next.focus({ preventScroll: true });
  }
  await refresh();
}
