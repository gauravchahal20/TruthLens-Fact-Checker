(() => {
  const PRESETS = {
    "Gemini": { backend: "gemini", url: "", model: "gemini-3.5-flash-lite", ph: "AIza...", help: 'Free tier at <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">aistudio.google.com/apikey</a> (supports text & image OCR).' },
    "OpenAI": { backend: "openai", url: "https://api.openai.com/v1", model: "gpt-4o-mini", ph: "sk-...", help: "Official OpenAI API key." },
    "Anthropic (Claude)": { backend: "anthropic", url: "https://api.anthropic.com/v1", model: "claude-3-5-haiku-latest", ph: "sk-ant-...", help: "Requires TruthLens Python Backend URL (Anthropic blocks direct browser CORS)." },
    "Groq": { backend: "openai", url: "https://api.groq.com/openai/v1", model: "llama-3.3-70b-versatile", ph: "gsk_...", help: 'Fast free & paid inference via <a href="https://console.groq.com/keys" target="_blank" rel="noopener">console.groq.com</a>.' },
    "Cerebras": { backend: "openai", url: "https://api.cerebras.ai/v1", model: "llama-3.3-70b", ph: "csk-...", help: "Fast inference via cloud.cerebras.ai." },
    "DeepSeek": { backend: "openai", url: "https://api.deepseek.com/v1", model: "deepseek-chat", ph: "sk-...", help: "DeepSeek API via platform.deepseek.com." },
    "Mistral": { backend: "openai", url: "https://api.mistral.ai/v1", model: "mistral-small-latest", ph: "Mistral API key", help: "Mistral console API key." },
    "OpenRouter": { backend: "openai", url: "https://openrouter.ai/api/v1", model: "google/gemini-2.0-flash-001", ph: "sk-or-...", help: "100+ free & paid models via openrouter.ai." },
    "Together AI": { backend: "openai", url: "https://api.together.xyz/v1", model: "meta-llama/Llama-3.3-70B-Instruct-Turbo", ph: "Together API key", help: "Open-weights inference via api.together.ai." },
    "xAI (Grok)": { backend: "openai", url: "https://api.x.ai/v1", model: "grok-3-mini", ph: "xai-...", help: "Grok API via console.x.ai." },
    "Hugging Face": { backend: "openai", url: "https://router.huggingface.co/v1", model: "Qwen/Qwen2.5-72B-Instruct", ph: "hf_...", help: "Hugging Face Inference Router token." },
    "NVIDIA NIM": { backend: "openai", url: "https://integrate.api.nvidia.com/v1", model: "meta/llama-3.1-70b-instruct", ph: "nvapi-...", help: "Free credits via build.nvidia.com." },
    "Fireworks AI": { backend: "openai", url: "https://api.fireworks.ai/inference/v1", model: "accounts/fireworks/models/llama-v3p3-70b-instruct", ph: "fw_...", help: "Fast inference via fireworks.ai." },
    "Perplexity": { backend: "openai", url: "https://api.perplexity.ai", model: "sonar", ph: "pplx-...", help: "Perplexity Sonar models." },
    "Custom (Ollama / vLLM / Other)": { backend: "openai", url: "http://localhost:11434/v1", model: "llama3.1", ph: "API key (optional for Ollama)", optional: true, help: "Any OpenAI-compatible /v1 endpoint." },
  };

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const provSel = $("providerSelect");
  Object.keys(PRESETS).forEach((name) => {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    provSel.appendChild(opt);
  });

  function loadSession() {
    try { return JSON.parse(sessionStorage.getItem("tl_byok") || "null"); } catch { return null; }
  }
  function saveSession(cfg) {
    if (!cfg) sessionStorage.removeItem("tl_byok");
    else sessionStorage.setItem("tl_byok", JSON.stringify(cfg));
  }
  function maskKey(k) {
    if (!k) return "";
    return k.length > 6 ? `••••${k.slice(-4)}` : "••••";
  }

  function syncPresetUI() {
    const p = PRESETS[provSel.value];
    $("apiKeyInput").placeholder = p.ph;
    $("modelInput").value = p.model;
    $("baseUrlInput").value = p.url;
    $("baseUrlGroup").classList.toggle("hidden", p.backend !== "openai");
    $("providerHelp").innerHTML = p.help;
  }

  function renderTopBar() {
    const cfg = loadSession();
    const bar = $("apiStatusBar");
    const toggleBtn = $("btnToggleDrawer");
    const clearBtn = $("btnClearKey");
    if (cfg) {
      bar.className = "api-bar byok";
      const suffix = cfg.key ? ` · key <code>${esc(maskKey(cfg.key))}</code>` : " · local endpoint";
      bar.innerHTML = `<span><strong>✓ API key active</strong> · ${esc(cfg.provider)} (<code>${esc(cfg.model)}</code>)${suffix}</span>`;
      toggleBtn.textContent = $("apiDrawer").classList.contains("hidden") ? "Change Key" : "Close";
      toggleBtn.className = "btn btn-secondary";
      clearBtn.classList.remove("hidden");
    } else {
      bar.className = "api-bar missing";
      bar.innerHTML = `<span><strong>⚠ API key not added</strong> — Click <strong>Add API Key</strong> to enter your own key and verify live claims.</span>`;
      toggleBtn.textContent = $("apiDrawer").classList.contains("hidden") ? "Add API Key" : "Close";
      toggleBtn.className = $("apiDrawer").classList.contains("hidden") ? "btn btn-primary" : "btn btn-secondary";
      clearBtn.classList.add("hidden");
    }
  }

  provSel.addEventListener("change", syncPresetUI);
  $("btnToggleDrawer").addEventListener("click", () => {
    $("apiDrawer").classList.toggle("hidden");
    renderTopBar();
  });
  $("btnClearKey").addEventListener("click", () => {
    saveSession(null);
    $("apiKeyInput").value = "";
    renderTopBar();
  });
  $("btnApplyKey").addEventListener("click", () => {
    const name = provSel.value;
    const p = PRESETS[name];
    const key = ($("apiKeyInput").value || "").trim();
    const model = ($("modelInput").value || p.model).trim();
    const url = ($("baseUrlInput").value || p.url).trim();
    if (/\s/.test(key)) return showMsg("API key cannot contain spaces.", true);
    if (!key && !p.optional) return showMsg(`Please paste your ${name} API key first.`, true);
    if (p.backend === "openai" && (!url || !model)) return showMsg("Please enter both Base URL and Model name.", true);
    saveSession({ provider: name, backend: p.backend, key, model, url });
    $("apiDrawer").classList.add("hidden");
    showMsg("");
    renderTopBar();
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
      const isText = btn.dataset.tab === "text";
      $("tabText").classList.toggle("hidden", !isText);
      $("tabImage").classList.toggle("hidden", isText);
    });
  });

  // Examples
  document.querySelectorAll(".ex-card").forEach((card) => {
    card.addEventListener("click", () => { $("claimInput").value = card.dataset.ex; });
  });

  function showMsg(text, isErr = false) {
    $("statusMsg").innerHTML = text ? `<div class="${isErr ? "alert-err" : "glass"}" style="margin-top:0.8rem;">${esc(text)}</div>` : "";
  }

  function parseJsonLoose(raw) {
    const clean = String(raw || "").trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();
    const tryParse = (s) => JSON.parse(s.replace(/,\s*([}\]])/g, "$1"));
    try { return tryParse(clean); } catch {}
    const m = clean.match(/(\{[\s\S]*\}|\[[\s\S]*\])/);
    if (m) return tryParse(m[0]);
    throw new Error("Model did not return valid JSON.");
  }

  async function callBrowserLLM(cfg, prompt, imageData = null) {
    if (cfg.backend === "anthropic") {
      throw new Error("Anthropic blocks direct browser requests (CORS). Add a TruthLens Python Backend URL in the API drawer, or switch to Gemini / OpenAI / Groq / OpenRouter.");
    }
    if (cfg.backend === "gemini") {
      const parts = imageData ? [{ inline_data: { mime_type: imageData.mime, data: imageData.b64 } }, { text: prompt }] : [{ text: prompt }];
      const preferred = cfg._workingModel || cfg.model || "gemini-3.5-flash-lite";
      const fallback = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"];
      const candidates = [preferred, ...fallback.filter((m) => m !== preferred)].slice(0, 4);
      let lastStatus = 503;
      for (let i = 0; i < candidates.length; i++) {
        if (i > 0) await new Promise((r) => setTimeout(r, 250));
        let res;
        try {
          res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(candidates[i])}:generateContent?key=${encodeURIComponent(cfg.key)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            signal: AbortSignal.timeout(12000),
            body: JSON.stringify({
              contents: [{ parts }],
              generationConfig: { temperature: 0, responseMimeType: "application/json" },
            }),
          });
        } catch {
          lastStatus = 504;
          continue;
        }
        if (res.ok) {
          const data = await res.json();
          const txt = data?.candidates?.[0]?.content?.parts?.[0]?.text || "";
          try {
            const parsed = parseJsonLoose(txt);
            cfg._workingModel = candidates[i];
            return parsed;
          } catch {
            lastStatus = 502;
            continue;
          }
        }
        lastStatus = res.status;
        if (res.status === 401 || res.status === 403) throw new Error("Gemini API key rejected. Check your key in Add API Key.");
        if (res.status === 400) {
          const err = await res.text().catch(() => "");
          if (/api_key_invalid|api key not valid/i.test(err)) throw new Error("Gemini API key is invalid. Check your key in Add API Key.");
          continue;
        }
        if (res.status === 429 && i === candidates.length - 1) throw new Error("Gemini rate limit or quota reached. Try another provider or wait a moment.");
        if ([404, 429, 500, 502, 503, 504].includes(res.status)) continue;
        throw new Error(`Gemini error (HTTP ${res.status}).`);
      }
      throw new Error(`Gemini servers are temporarily busy (HTTP ${lastStatus}). Please retry or switch to Groq/OpenAI.`);
    }
    if (imageData) throw new Error("Image OCR requires a Gemini API key or Python backend.");
    const headers = { "Content-Type": "application/json" };
    if (cfg.key) headers["Authorization"] = `Bearer ${cfg.key}`;
    const res = await fetch(`${cfg.url.replace(/\/+$/, "")}/chat/completions`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        model: cfg.model,
        temperature: 0,
        messages: [{ role: "user", content: prompt }],
      }),
    });
    if (!res.ok) {
      if (res.status === 401 || res.status === 403) throw new Error(`${cfg.provider} API key rejected. Please check your key.`);
      if (res.status === 429) throw new Error(`${cfg.provider} rate limit exceeded (429). Wait a moment or try another key.`);
      throw new Error(`${cfg.provider} error (HTTP ${res.status}).`);
    }
    const data = await res.json();
    return parseJsonLoose(data?.choices?.[0]?.message?.content || "");
  }

  function extractRelevantBody(fullText, focusText, maxLen = 2800) {
    const cleanLead = fullText.slice(0, 1100).replace(/\s+/g, " ").trim();
    if (fullText.length <= 1200) return fullText.replace(/\s+/g, " ").trim().slice(0, maxLen);
    const tok = (s) => new Set((String(s || "").toLowerCase().match(/\p{L}+|\p{N}+/gu) || []));
    const ta = tok(focusText);
    const rest = fullText.slice(1100);
    const sections = rest.split(/\n(?===[^=])/).filter((s) => s.trim().length > 40);
    const chunks = sections.length >= 2 ? sections : rest.split(/\n{2,}/).filter((s) => s.trim().length > 40);
    const scored = chunks.map((chunk) => {
      const body = chunk.replace(/\s+/g, " ").trim();
      const tb = tok(body);
      let ov = 0;
      for (const t of ta) if (tb.has(t)) ov++;
      const sim = (ta.size && tb.size) ? ov / Math.sqrt(ta.size * tb.size) : 0;
      const histBoost = /\b(history|origin|invent|patent|abolish|dissolv|1[5-9]\d{2}|visible|space|moon)\b/i.test(body) ? 0.08 : 0;
      return { body, score: sim + histBoost };
    });
    scored.sort((a, b) => b.score - a.score);
    let out = cleanLead;
    for (const s of scored.slice(0, 2)) {
      if (out.length >= maxLen) break;
      out += " ... " + s.body.slice(0, Math.max(300, maxLen - out.length - 5));
    }
    return out.slice(0, maxLen);
  }

  async function searchWikipedia(query, lang, focusText = "") {
    const code = (lang || "en").slice(0, 2).toLowerCase();
    const api = `https://${code}.wikipedia.org/w/api.php`;
    const sRes = await fetch(`${api}?action=query&list=search&srsearch=${encodeURIComponent(query)}&srlimit=4&format=json&origin=*`);
    if (!sRes.ok) return [];
    const sJson = await sRes.json();
    const rawTitles = (sJson?.query?.search || []).map((x) => x.title);
    const nonDisambig = rawTitles.filter((t) => !/\(disambiguation\)$/i.test(t));
    const titles = (nonDisambig.length ? nonDisambig : rawTitles).slice(0, 3);
    if (!titles.length) return [];
    const [eRes, topRes] = await Promise.all([
      fetch(`${api}?action=query&prop=extracts&exintro=1&explaintext=1&exchars=2200&exlimit=4&titles=${encodeURIComponent(titles.join("|"))}&redirects=1&format=json&origin=*`),
      fetch(`${api}?action=query&prop=extracts&explaintext=1&titles=${encodeURIComponent(titles[0])}&redirects=1&format=json&origin=*`).catch(() => null),
    ]);
    if (!eRes.ok) return [];
    const pages = Object.values((await eRes.json())?.query?.pages || {});
    if (topRes && topRes.ok) {
      const topPages = Object.values((await topRes.json())?.query?.pages || {});
      const topExtract = topPages[0]?.extract;
      if (topExtract && pages.length) {
        const match = pages.find((p) => (p.title || "").toLowerCase() === (topPages[0].title || "").toLowerCase());
        if (match && topExtract.length > (match.extract || "").length) match.extract = topExtract;
      }
    }
    const rankOf = new Map(titles.map((t, idx) => [t.toLowerCase(), idx]));
    pages.sort((a, b) => (rankOf.get((a.title || "").toLowerCase()) ?? 99) - (rankOf.get((b.title || "").toLowerCase()) ?? 99));
    return pages.filter((p) => p.extract).map((p, idx) => ({
      title: p.title,
      url: `https://${code}.wikipedia.org/wiki/${encodeURIComponent(p.title.replace(/ /g, "_"))}`,
      text: idx === 0 ? extractRelevantBody(p.extract, focusText || query, 2800) : p.extract.replace(/\s+/g, " ").trim().slice(0, 1600),
      source: "wikipedia",
      credibility: 0.8,
    }));
  }

  async function verifyViaBackend(baseUrl, cfg, text, opts) {
    const res = await fetch(`${baseUrl}/api/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        provider: cfg.backend,
        api_key: cfg.key,
        base_url: cfg.url,
        model: cfg.model,
        options: opts,
      }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `Server error (${res.status})`);
    return data.results || [];
  }

  async function retrieveEvidence(hasSearchApi, c, lang, opts) {
    if (hasSearchApi) {
      try {
        const res = await fetch("./api/search", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            claim: c.claim,
            lang,
            queries_en: c.queries_en || [c.claim],
            queries_orig: c.queries_orig || [],
            options: opts,
          }),
        });
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data.evidence)) return data.evidence;
        }
      } catch {}
    }
    const queries = [...(opts.en || lang === "en" ? (c.queries_en || [c.claim]).slice(0, 4) : [])];
    const origQueries = lang !== "en" ? (c.queries_orig || [c.claim]).slice(0, 3) : [];
    const groups = await Promise.all([
      ...queries.map((q) => searchWikipedia(q, "en", c.claim)),
      ...origQueries.map((q) => searchWikipedia(q, lang, c.claim)),
    ]);
    const out = [];
    const seen = new Set();
    for (let round = 0; round < 3 && out.length < 8; round++) {
      for (const grp of groups) {
        if (out.length >= 8) break;
        const item = grp.find((e) => !seen.has(e.url));
        if (item) { seen.add(item.url); out.push(item); }
      }
    }
    return out;
  }

  async function verifyDirectBrowser(cfg, text, opts, hasSearchApi = false) {
    showMsg("1/3 Analyzing claim and language…");
    const planPrompt = `Analyze this text for fact-checking. Detect language code ("en", "hi", "pa", etc.). ` +
      `Split into up to 3 atomic checkable claims while strictly preserving negations (never/not). ` +
      `For queries_en and queries_orig, write up to 4 short exact Wikipedia-style entity queries (e.g. "Samurai", "Fax", "Abraham Lincoln") — ONE per key person, invention, event, or timeframe in the claim (never combine entities or search the whole sentence). ` +
      `Return JSON only: {"lang":"en","claims":[{"claim":"...","subclaims":["..."],"queries_en":["..."],"queries_orig":["..."]}]}\n\nText: ${text}`;
    let plan = await callBrowserLLM(cfg, planPrompt);
    if (Array.isArray(plan)) plan = plan[0];
    const lang = plan?.lang || "en";
    const claims = (plan?.claims || [{ claim: text, subclaims: [text], queries_en: [text], queries_orig: [] }]).slice(0, 3);
    const out = [];

    for (let ci = 0; ci < claims.length; ci++) {
      const c = claims[ci];
      showMsg(`2/3 Searching live sources for claim ${ci + 1}/${claims.length}…`);
      const ev = await retrieveEvidence(hasSearchApi, c, lang, opts);

      const evTxt = ev.length ? ev.map((e, i) => `[${i}] (${e.source}) ${e.title}: ${e.text}`).join("\n\n") : "No evidence retrieved.";
      const subs = opts.split && (c.subclaims || []).length ? c.subclaims : [c.claim];
      showMsg(`3/3 Verifying against ${ev.length} retrieved sources…`);
      const verPrompt = `Fact-check each sub-claim strictly against the evidence below. Never cite missing indices. ` +
        `Combine dates, lifespans, or facts across multiple evidence snippets ([0], [1], [2], ...) when evaluating overlaps. ` +
        `Confidence scale: 0.15-0.45 unclear, 0.50-0.75 mixed, 0.80-0.92 well-supported, 0.93-0.99 unambiguous.\n` +
        `Return JSON only: {"subclaims":[{"id":0,"label":"SUPPORTED|REFUTED|NOT_ENOUGH_INFO","confidence":0.85,"stances":{"0":"supports|refutes"},"reason":"..."}],"explanation":"...","share_text":"..."}\n\n` +
        `Claim: ${c.claim}\nSub-claims:\n${subs.map((s, i) => `${i}: ${s}`).join("\n")}\n\nEvidence:\n${evTxt}`;
      let ver = await callBrowserLLM(cfg, verPrompt);
      if (Array.isArray(ver)) ver = ver[0];
      let sr = (ver?.subclaims || []).map((s, idx) => ({
        text: subs[s.id ?? idx] || c.claim,
        label: ev.length && Object.keys(s.stances || {}).length ? (s.label || "NOT_ENOUGH_INFO") : "NOT_ENOUGH_INFO",
        confidence: Math.max(0, Math.min(0.99, Number(s.confidence ?? 0.5))),
        reason: s.reason || "",
        stances: s.stances || {},
      }));
      let aggLabel = "NOT_ENOUGH_INFO";
      if (sr.some((s) => s.label === "REFUTED")) aggLabel = "REFUTED";
      else if (sr.length && sr.every((s) => s.label === "SUPPORTED")) aggLabel = "SUPPORTED";
      let conf = sr.length ? Math.min(...sr.map((s) => s.confidence)) : 0;

      // Double-check uncertain claims via one targeted follow-up retrieval when enabled
      if (opts.debate && (aggLabel === "NOT_ENOUGH_INFO" || conf < 0.75)) {
        showMsg(`Double-checking uncertain claim ${ci + 1}/${claims.length}…`);
        try {
          const gap = await callBrowserLLM(
            cfg,
            `The current evidence for "${c.claim}" was inconclusive (${aggLabel}, ${Math.round(conf * 100)}%). ` +
            `Suggest up to 2 specific encyclopedic Wikipedia search queries for missing dates, people, or facts. ` +
            `Return JSON only: {"queries":["..."]}`
          );
          const extraQs = (gap?.queries || []).slice(0, 2);
          if (extraQs.length) {
            const extraEv = await retrieveEvidence(hasSearchApi, { claim: c.claim, queries_en: extraQs, queries_orig: [] }, "en", opts);
            const known = new Set(ev.map((e) => e.url));
            extraEv.forEach((e) => { if (!known.has(e.url)) { known.add(e.url); ev.push(e); } });
            if (ev.length) {
              const evTxt2 = ev.slice(0, 8).map((e, i) => `[${i}] (${e.source}) ${e.title}: ${e.text}`).join("\n\n");
              const ver2 = await callBrowserLLM(
                cfg,
                verPrompt.replace(/Evidence:\n[\s\S]*$/, `Evidence:\n${evTxt2}`)
              );
              const v2 = Array.isArray(ver2) ? ver2[0] : ver2;
              if (v2?.subclaims?.length) {
                ver = v2;
                sr = v2.subclaims.map((s, idx) => ({
                  text: subs[s.id ?? idx] || c.claim,
                  label: ev.length && Object.keys(s.stances || {}).length ? (s.label || "NOT_ENOUGH_INFO") : "NOT_ENOUGH_INFO",
                  confidence: Math.max(0, Math.min(0.99, Number(s.confidence ?? 0.5))),
                  reason: s.reason || "",
                  stances: s.stances || {},
                }));
                aggLabel = "NOT_ENOUGH_INFO";
                if (sr.some((s) => s.label === "REFUTED")) aggLabel = "REFUTED";
                else if (sr.length && sr.every((s) => s.label === "SUPPORTED")) aggLabel = "SUPPORTED";
                conf = sr.length ? Math.min(...sr.map((s) => s.confidence)) : 0;
              }
            }
          }
        } catch {}
      }
      const citedCount = new Set(sr.flatMap((s) => Object.keys(s.stances || {}))).size;
      const evStrength = ev.length ? (citedCount ? Math.min(0.95, 0.55 + 0.15 * Math.min(2, citedCount)) : 0.35) : 0.0;
      out.push({
        claim: c.claim,
        lang,
        label: aggLabel,
        confidence: conf,
        explanation: ver?.explanation || "",
        share_text: ver?.share_text || "",
        subclaims: sr,
        evidence: ev,
        evidence_strength: evStrength,
      });
    }
    return out;
  }

  function renderResults(results) {
    const badge = {
      SUPPORTED: ["Supported", "#2f7d57", "rgba(120,200,160,.28)"],
      REFUTED: ["Refuted", "#c0475e", "rgba(240,130,150,.28)"],
      NOT_ENOUGH_INFO: ["Not enough info", "#b9741f", "rgba(245,190,110,.34)"],
    };
    $("resultsArea").innerHTML = results.map((r, ri) => {
      const [lblText, colour, soft] = badge[r.label] || badge.NOT_ENOUGH_INFO;
      const pct = Math.round((r.confidence || 0) * 100);
      const evPct = Math.round((r.evidence_strength ?? 0.6) * 100);
      const evClr = evPct >= 70 ? "#1f8f5f" : (evPct >= 45 ? "#c57b1b" : "#c0475e");
      return `
      <article class="glass" style="margin-top:1rem;">
        <div class="verdict">
          <div class="ring" style="--p:${pct};--c:${colour}">
            <div class="ring-inner"><b>${pct}%</b><small>confidence</small></div>
          </div>
          <div style="flex:1;min-width:240px;">
            <span class="pill" style="color:${colour};background:${soft}">${lblText}</span>
            <p class="claim-title">${esc(r.claim)}</p>
            <div style="margin-top:0.6rem;">
              <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:var(--muted);">
                <span>Evidence grounding</span><strong style="color:${evClr}">${evPct}%</strong>
              </div>
              <div class="meter-track"><div class="meter-fill" style="width:${evPct}%;background:${evClr};"></div></div>
            </div>
          </div>
        </div>
        <div class="chips">
          <span class="chip">Evidence sources <b>${(r.evidence || []).length}</b></span>
          <span class="chip">Language <b>${esc(r.lang || "en")}</b></span>
        </div>
        ${r.explanation ? `<div style="margin-top:1rem;"><strong>Why:</strong><p style="margin:0.3rem 0 0;color:var(--ink);font-size:0.93rem;">${esc(r.explanation)}</p></div>` : ""}
        ${r.share_text ? `<div style="margin-top:1rem;"><strong style="font-size:0.86rem;">Forward-ready correction:</strong><div class="share-box" style="margin-top:0.35rem;"><span>${esc(r.share_text)}</span><button class="btn btn-secondary" type="button" onclick="navigator.clipboard.writeText(${JSON.stringify(r.share_text)})">Copy</button></div></div>` : ""}
        ${(r.evidence || []).length ? `<details style="margin-top:1rem;"><summary style="cursor:pointer;font-weight:500;">Sources (${r.evidence.length})</summary><div style="margin-top:0.5rem;">${r.evidence.map((e, i) => `<div class="ev-item"><b>[${i}]</b> <a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.title || e.url)}</a> <small>(${esc(e.source || "web")})</small><div style="color:var(--muted);font-size:0.84rem;margin-top:0.2rem;">${esc((e.text || "").slice(0, 220))}…</div></div>`).join("")}</div></details>` : ""}
      </article>`;
    }).join("");
  }

  $("btnCheck").addEventListener("click", async () => {
    const cfg = loadSession();
    const text = ($("claimInput").value || "").trim();
    if (!cfg) {
      $("apiDrawer").classList.remove("hidden");
      renderTopBar();
      return showMsg("Please add your API key above before verifying claims.", true);
    }
    if (!text) return showMsg("Please enter a claim or forwarded message first.", true);
    const opts = {
      split: $("optSplit").checked,
      en: $("optEn").checked,
      trust: $("optTrust").checked,
      debate: $("optDebate").checked,
      sources: $("optSources").value,
    };
    const cacheKey = `tl_res_${cfg.backend}_${cfg.model}_${JSON.stringify(opts)}_${text.toLowerCase()}`;
    try {
      const cached = sessionStorage.getItem(cacheKey);
      if (cached) {
        showMsg("");
        return renderResults(JSON.parse(cached));
      }
    } catch {}
    $("btnCheck").disabled = true;
    showMsg("Checking sources and verifying claim…");
    $("resultsArea").innerHTML = "";
    try {
      let hasBackend = false;
      if (window.location.protocol.startsWith("http")) {
        const probe = await fetch("./api/health").catch(() => null);
        if (probe && probe.ok) hasBackend = true;
      }
      const results = (hasBackend && cfg.backend === "anthropic")
        ? await verifyViaBackend(".", cfg, text, opts)
        : await verifyDirectBrowser(cfg, text, opts, hasBackend);
      try { sessionStorage.setItem(cacheKey, JSON.stringify(results)); } catch {}
      showMsg("");
      renderResults(results);
    } catch (err) {
      showMsg(err.message || "Verification failed.", true);
    } finally {
      $("btnCheck").disabled = false;
    }
  });

  $("imageInput").addEventListener("change", (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      $("imagePreview").src = reader.result;
      $("imagePreviewWrap").classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  });

  $("btnExtractImage").addEventListener("click", async () => {
    const cfg = loadSession();
    const file = $("imageInput").files?.[0];
    if (!cfg) {
      $("apiDrawer").classList.remove("hidden");
      renderTopBar();
      return showMsg("Please add a Gemini API key above to read images.", true);
    }
    if (!file) return showMsg("Please upload an image first.", true);
    $("btnExtractImage").disabled = true;
    showMsg("Reading claim from image…");
    try {
      const dataUrl = await new Promise((resolve) => {
        const r = new FileReader();
        r.onload = () => resolve(r.result);
        r.readAsDataURL(file);
      });
      const b64 = String(dataUrl).split(",")[1];
      const out = await callBrowserLLM(
        cfg,
        'Read all text in this image and extract the factual claim(s) as plain text. Return JSON only: {"text": "..."}',
        { mime: file.type || "image/png", b64 }
      );
      if (!out?.text) return showMsg("No readable claim text found in image.", true);
      $("claimInput").value = out.text;
      document.querySelector('[data-tab="text"]').click();
      showMsg("Claim extracted! Click Check Claim to verify.");
    } catch (err) {
      showMsg(err.message || "Could not extract image text.", true);
    } finally {
      $("btnExtractImage").disabled = false;
    }
  });

  syncPresetUI();
  renderTopBar();
})();
