/**
 * TruthLens Netlify Function API (/api/health, /api/verify, /api/ocr)
 * Supports 15+ BYOK LLM providers (including Anthropic Claude without CORS issues),
 * cross-lingual Wikipedia + DuckDuckGo web search, credibility ranking, and grounding guard.
 */

const CREDIBILITY = {
  "pib.gov.in": 1.0, "who.int": 1.0, "nih.gov": 1.0, "un.org": 0.95,
  "nature.com": 0.95, "sciencedirect.com": 0.9, "reuters.com": 0.9, "apnews.com": 0.9,
  "factcheck.org": 0.9, "bbc.com": 0.85, "bbc.co.uk": 0.85, "altnews.in": 0.85,
  "boomlive.in": 0.85, "snopes.com": 0.85, "thehindu.com": 0.8, "wikipedia.org": 0.8,
};

const TLD_PRIORS = [[".gov.in", 1.0], [".nic.in", 1.0], [".gov", 0.95], [".edu", 0.85], [".ac.in", 0.85]];

function credibilityOf(rawUrl) {
  try {
    const host = new URL(rawUrl).hostname.toLowerCase();
    for (const [domain, score] of Object.entries(CREDIBILITY)) {
      if (host === domain || host.endsWith("." + domain)) return score;
    }
    for (const [suffix, score] of TLD_PRIORS) {
      if (host.endsWith(suffix)) return score;
    }
  } catch {}
  return 0.5;
}

function lexicalSimilarity(a, b) {
  const tok = (s) => new Set((String(s || "").toLowerCase().match(/\p{L}+|\p{N}+/gu) || []));
  const ta = tok(a), tb = tok(b);
  if (!ta.size || !tb.size) return 0;
  let overlap = 0;
  for (const t of ta) if (tb.has(t)) overlap++;
  return overlap / Math.sqrt(ta.size * tb.size);
}

function parseJsonLoose(raw) {
  const clean = String(raw || "").trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();
  const tryParse = (s) => {
    const fixed = s.replace(/,\s*([}\]])/g, "$1");
    const parsed = JSON.parse(fixed);
    return Array.isArray(parsed) && parsed.length === 1 && typeof parsed[0] === "object" ? parsed[0] : parsed;
  };
  try {
    return tryParse(clean);
  } catch {}
  const m = clean.match(/(\{[\s\S]*\}|\[[\s\S]*\])/);
  if (m) {
    return tryParse(m[0]);
  }
  throw new Error("Model did not return valid JSON.");
}

const GEMINI_FALLBACK_CHAIN = [
  "gemini-3.5-flash-lite",
  "gemini-3.1-flash-lite",
  "gemini-3.5-flash",
  "gemini-3.6-flash",
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function callLLM(cfg, prompt, image = null) {
  const { provider, apiKey, baseUrl, model } = cfg;
  if (provider === "gemini") {
    if (!apiKey) throw new Error("Gemini API key is required.");
    const parts = image ? [{ inline_data: { mime_type: image.mime, data: image.b64 } }, { text: prompt }] : [{ text: prompt }];
    const primary = model || "gemini-3.5-flash-lite";
    const candidates = [primary, ...GEMINI_FALLBACK_CHAIN.filter((m) => m !== primary)].slice(0, 4);
    let lastStatus = 503;

    for (let i = 0; i < candidates.length; i++) {
      const m = candidates[i];
      if (i > 0) await sleep(250);
      let res;
      try {
        res = await fetch(
          `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(m)}:generateContent?key=${encodeURIComponent(apiKey)}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            signal: AbortSignal.timeout(9000),
            body: JSON.stringify({ contents: [{ parts }], generationConfig: { temperature: 0, responseMimeType: "application/json" } }),
          }
        );
      } catch {
        lastStatus = 504;
        continue;
      }
      if (res.ok) {
        const data = await res.json();
        try {
          const parsed = parseJsonLoose(data?.candidates?.[0]?.content?.parts?.[0]?.text || "");
          cfg.model = m; // sticky working model so subsequent steps don't re-hit overloaded models
          return parsed;
        } catch {
          lastStatus = 502;
          continue;
        }
      }
      lastStatus = res.status;
      if (res.status === 401 || res.status === 403) {
        throw new Error("Gemini API key rejected. Please check your key in Add API Key.");
      }
      if (res.status === 400) {
        const errBody = await res.text().catch(() => "");
        if (/api_key_invalid|api key not valid/i.test(errBody)) {
          throw new Error("Gemini API key is invalid. Please check your key in Add API Key.");
        }
        continue;
      }
      if (res.status === 429) {
        if (i < candidates.length - 1) continue;
        throw new Error("Gemini rate limit or quota exceeded (429). Wait a moment or switch provider.");
      }
      if ([404, 500, 502, 503, 504].includes(res.status)) {
        continue;
      }
      throw new Error(`Gemini error (HTTP ${res.status}).`);
    }
    throw new Error(`Gemini servers are temporarily busy (HTTP ${lastStatus}). Please retry or switch to Groq/OpenAI.`);
  }

  if (image) throw new Error("Image OCR is supported on Gemini only. Switch provider to Gemini or paste claim text.");

  if (provider === "anthropic") {
    if (!apiKey) throw new Error("Anthropic API key is required.");
    const res = await fetch(`${(baseUrl || "https://api.anthropic.com/v1").replace(/\/+$/, "")}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-api-key": apiKey, "anthropic-version": "2023-06-01" },
      body: JSON.stringify({
        model: model || "claude-3-5-haiku-latest",
        max_tokens: 2048,
        temperature: 0,
        system: "Respond with strictly valid JSON only, no markdown fences or extra text.",
        messages: [{ role: "user", content: prompt }],
      }),
    });
    if (res.status === 401 || res.status === 403) throw new Error("Anthropic API key rejected.");
    if (res.status === 429) throw new Error("Anthropic rate limit exceeded (429).");
    if (!res.ok) throw new Error(`Anthropic error (HTTP ${res.status}).`);
    const data = await res.json();
    const txt = (data.content || []).filter((b) => b.type === "text").map((b) => b.text).join("");
    return parseJsonLoose(txt);
  }

  const endpoint = `${(baseUrl || "https://api.openai.com/v1").replace(/\/+$/, "")}/chat/completions`;
  const headers = { "Content-Type": "application/json" };
  if (apiKey) headers["Authorization"] = `Bearer ${apiKey}`;
  const res = await fetch(endpoint, {
    method: "POST",
    headers,
    body: JSON.stringify({ model, temperature: 0, messages: [{ role: "user", content: prompt }] }),
  });
  if (res.status === 401 || res.status === 403) throw new Error("API key invalid or unauthorized for selected provider.");
  if (res.status === 429) throw new Error("Provider rate limit or quota exceeded (429).");
  if (!res.ok) throw new Error(`Provider error (HTTP ${res.status}).`);
  const data = await res.json();
  return parseJsonLoose(data?.choices?.[0]?.message?.content || "");
}

const WIKI_HEADERS = { "User-Agent": "TruthLens/1.0 (https://truthlens-verify.netlify.app)" };

function extractRelevantBody(fullText, focusText, maxLen = 2800) {
  const cleanLead = fullText.slice(0, 1100).replace(/\s+/g, " ").trim();
  if (fullText.length <= 1200) return fullText.replace(/\s+/g, " ").trim().slice(0, maxLen);
  const rest = fullText.slice(1100);
  const sections = rest.split(/\n(?===[^=])/).filter((s) => s.trim().length > 40);
  const chunks = sections.length >= 2 ? sections : rest.split(/\n{2,}/).filter((s) => s.trim().length > 40);
  const scored = chunks.map((chunk) => {
    const body = chunk.replace(/\s+/g, " ").trim();
    const sim = lexicalSimilarity(focusText, body);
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
  try {
    const sRes = await fetch(`${api}?action=query&list=search&srsearch=${encodeURIComponent(query)}&srlimit=4&format=json`, {
      headers: WIKI_HEADERS,
      signal: AbortSignal.timeout(3000),
    });
    if (!sRes.ok) return [];
    const rawTitles = ((await sRes.json())?.query?.search || []).map((x) => x.title);
    const nonDisambig = rawTitles.filter((t) => !/\(disambiguation\)$/i.test(t));
    const titles = (nonDisambig.length ? nonDisambig : rawTitles).slice(0, 3);
    if (!titles.length) return [];
    const [eRes, topRes] = await Promise.all([
      fetch(`${api}?action=query&prop=extracts&exintro=1&explaintext=1&exchars=2200&exlimit=4&titles=${encodeURIComponent(titles.join("|"))}&redirects=1&format=json`, {
        headers: WIKI_HEADERS,
        signal: AbortSignal.timeout(3000),
      }),
      fetch(`${api}?action=query&prop=extracts&explaintext=1&titles=${encodeURIComponent(titles[0])}&redirects=1&format=json`, {
        headers: WIKI_HEADERS,
        signal: AbortSignal.timeout(3500),
      }).catch(() => null),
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
      rankBonus: 0.35 / (idx + 1),
    }));
  } catch {
    return [];
  }
}

async function searchGoogleNews(query) {
  try {
    const res = await fetch(`https://news.google.com/rss/search?q=${encodeURIComponent(query)}&hl=en&gl=US&ceid=US:en`, {
      headers: { "User-Agent": "Mozilla/5.0 (compatible; TruthLens/1.0)" },
      signal: AbortSignal.timeout(3500),
    });
    if (!res.ok) return [];
    const xml = await res.text();
    const items = [];
    const strip = (s) => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1").replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#x27;|&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim();
    const blocks = xml.split(/<item>/i);
    for (let i = 1; i < blocks.length && items.length < 5; i++) {
      const b = blocks[i];
      const titleM = b.match(/<title>([\s\S]*?)<\/title>/i);
      const linkM = b.match(/<link>([\s\S]*?)<\/link>/i);
      const srcM = b.match(/<source[^>]*url="([^"]+)"[^>]*>([\s\S]*?)<\/source>/i);
      const title = strip(titleM?.[1] || "");
      const url = srcM?.[1] || (linkM?.[1] || "").trim();
      if (!title || !url.startsWith("http")) continue;
      items.push({
        title,
        url,
        text: title,
        source: "web",
        credibility: credibilityOf(url),
        rankBonus: 0.06 / (items.length + 1),
      });
    }
    return items;
  } catch {
    return [];
  }
}

async function searchDuckDuckGo(query) {
  try {
    const res = await fetch(`https://html.duckduckgo.com/html/?q=${encodeURIComponent(query)}`, {
      headers: { "User-Agent": "Mozilla/5.0 (compatible; TruthLens/1.0)" },
      signal: AbortSignal.timeout(3500),
    });
    if (res.ok && res.status === 200) {
      const html = await res.text();
      const items = [];
      const strip = (s) => s.replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/\s+/g, " ").trim();
      const blocks = html.split(/class="[^"]*result__body[^"]*"/);
      for (let i = 1; i < blocks.length && items.length < 6; i++) {
        const b = blocks[i];
        const linkM = b.match(/<a[^>]*class="[^"]*result__a[^"]*"[^>]*>([\s\S]*?)<\/a>/i);
        const hrefM = (linkM?.[0] || b).match(/href="([^"]+)"/i);
        const snipM = b.match(/class="[^"]*result__snippet[^"]*"[^>]*>([\s\S]*?)<\/(?:a|div|span)>/i);
        if (!hrefM || !snipM) continue;
        let href = hrefM[1];
        const uddg = href.match(/uddg=([^&]+)/);
        if (uddg) href = decodeURIComponent(uddg[1]);
        if (!href.startsWith("http") || /bing\.com\/aclick|googleadservices|doubleclick/.test(href)) continue;
        const text = strip(snipM[1]);
        if (text) items.push({ title: strip(linkM?.[1] || href), url: href, text, source: "web", credibility: credibilityOf(href), rankBonus: 0.06 / (items.length + 1) });
      }
      if (items.length) return items;
    }
  } catch {}
  return await searchGoogleNews(query);
}

function rerankByGroups(claim, groups, useTrust) {
  const scoredGroups = groups.map((pool) => {
    const uniq = [];
    const seen = new Set();
    for (const e of pool) {
      const k = `${e.url}|${e.text.slice(0, 80)}`;
      if (!seen.has(k)) {
        seen.add(k);
        const cred = credibilityOf(e.url);
        const rankBonus = e.rankBonus || 0;
        uniq.push({ ...e, credibility: cred, score: lexicalSimilarity(claim, e.text) + rankBonus + (useTrust ? 0.15 * cred : 0) });
      }
    }
    uniq.sort((a, b) => b.score - a.score);
    return uniq;
  });
  // Round-robin pick across each query group first so every entity/sub-query is represented
  const out = [];
  const usedUrls = new Set();
  for (let round = 0; round < 4 && out.length < 8; round++) {
    for (const grp of scoredGroups) {
      if (out.length >= 8) break;
      const item = grp.find((x) => !usedUrls.has(x.url));
      if (item) {
        usedUrls.add(item.url);
        out.push(item);
      }
    }
  }
  return out;
}

function jsonResp(code, payload) {
  return new Response(JSON.stringify(payload), {
    status: code,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

export default async (req) => {
  const url = new URL(req.url);
  if (url.pathname === "/api/health" && req.method === "GET") {
    return jsonResp(200, { status: "ok", platform: "netlify" });
  }
  if (req.method !== "POST") return jsonResp(405, { error: "Method not allowed" });

  let body;
  try { body = await req.json(); } catch { return jsonResp(400, { error: "Invalid JSON body." }); }

  const llmCfg = {
    provider: (body.provider || "gemini").trim().toLowerCase(),
    apiKey: (body.api_key || "").trim(),
    baseUrl: (body.base_url || "").trim(),
    model: (body.model || "").trim(),
  };

  try {
    if (url.pathname === "/api/search") {
      const claim = String(body.claim || "").trim();
      const lang = String(body.lang || "en");
      const opts = body.options || {};
      const srcMode = opts.sources || "both";
      const qsEn = (opts.en !== false || lang === "en") ? (body.queries_en || [claim]).slice(0, 4) : [];
      const qsOrig = lang !== "en" ? (body.queries_orig || [claim]).slice(0, 3) : [];
      const fetches = [];
      if (srcMode === "both" || srcMode === "wiki") {
        for (const q of qsEn) fetches.push(searchWikipedia(q, "en", claim));
        for (const q of qsOrig) fetches.push(searchWikipedia(q, lang, claim));
      }
      if (srcMode === "both" || srcMode === "web") {
        for (const q of [...qsOrig, ...qsEn].slice(0, 3)) fetches.push(searchDuckDuckGo(q));
      }
      const groups = await Promise.all(fetches);
      return jsonResp(200, { evidence: rerankByGroups(claim, groups, opts.trust !== false) });
    }

    if (url.pathname === "/api/ocr") {
      if (!body.image_b64) return jsonResp(400, { error: "image_b64 is required." });
      const out = await callLLM(
        llmCfg,
        'Read ALL text in this image and extract the factual claim(s) as plain text. Return JSON only: {"text": "..."}',
        { mime: body.mime || "image/png", b64: body.image_b64 }
      );
      return jsonResp(200, { text: String(out?.text || "").trim() });
    }

    if (url.pathname === "/api/verify") {
      const text = String(body.text || "").trim().slice(0, 2000);
      if (!text) return jsonResp(400, { error: "Claim text is required." });
      const opts = body.options || {};
      const srcMode = opts.sources || "both";
      const plan = await callLLM(
        llmCfg,
        `Analyze this text for fact-checking. Detect language code ("en","hi","pa", etc.). ` +
        `Extract up to 3 checkable claims preserving negations strictly. ` +
        `For queries_en/queries_orig, write up to 4 short exact Wikipedia-style entity queries (e.g. "Samurai", "Fax", "Abraham Lincoln") — ONE per key person, invention, event, or date in the claim (do NOT combine entities or search the full sentence). ` +
        `Return JSON only: {"lang":"en","claims":[{"claim":"...","subclaims":["..."],"queries_en":["..."],"queries_orig":["..."]}]}\n\nText: ${text}`
      );
      const lang = plan?.lang || "en";
      const claims = (plan?.claims || [{ claim: text, subclaims: [text], queries_en: [text], queries_orig: [] }]).slice(0, 3);
      const results = await Promise.all(claims.map(async (c) => {
        const pool = [];
        const qsEn = (opts.en !== false || lang === "en") ? (c.queries_en || [c.claim]).slice(0, 4) : [];
        const qsOrig = lang !== "en" ? (c.queries_orig || [c.claim]).slice(0, 3) : [];
        const fetches = [];
        if (srcMode === "both" || srcMode === "wiki") {
          for (const q of qsEn) fetches.push(searchWikipedia(q, "en", c.claim));
          for (const q of qsOrig) fetches.push(searchWikipedia(q, lang, c.claim));
        }
        if (srcMode === "both" || srcMode === "web") {
          for (const q of [...qsOrig, ...qsEn].slice(0, 3)) fetches.push(searchDuckDuckGo(q));
        }
        const groups = await Promise.all(fetches);
        const ev = rerankByGroups(c.claim, groups, opts.trust !== false);
        const subs = opts.split !== false && (c.subclaims || []).length ? c.subclaims : [c.claim];
        const evTxt = ev.length ? ev.map((e, i) => `[${i}] (${e.source}) ${e.title}: ${e.text}`).join("\n\n") : "No evidence retrieved.";
        const ver = await callLLM(
          llmCfg,
          `Fact-check each sub-claim strictly using the evidence below. Cite only valid indices. ` +
          `Combine dates, lifespans, or facts across multiple evidence snippets ([0], [1], [2], ...) when evaluating overlaps.\n` +
          `Confidence rubric: 0.15-0.45 unclear, 0.50-0.75 mixed, 0.80-0.92 strong, 0.93-0.99 unambiguous.\n` +
          `Return JSON only: {"subclaims":[{"id":0,"label":"SUPPORTED|REFUTED|NOT_ENOUGH_INFO","confidence":0.85,"stances":{"0":"supports|refutes"},"reason":"..."}],"explanation":"...","share_text":"..."}\n\n` +
          `Claim: ${c.claim}\nSub-claims:\n${subs.map((s, i) => `${i}: ${s}`).join("\n")}\n\nEvidence:\n${evTxt}`
        );
        const sr = (ver?.subclaims || []).map((s, idx) => ({
          text: subs[s.id ?? idx] || c.claim,
          label: ev.length && Object.keys(s.stances || {}).length ? (s.label || "NOT_ENOUGH_INFO") : "NOT_ENOUGH_INFO",
          confidence: Math.max(0, Math.min(0.99, Number(s.confidence ?? 0.5))),
          reason: s.reason || "",
          stances: s.stances || {},
        }));
        let agg = "NOT_ENOUGH_INFO";
        if (sr.some((s) => s.label === "REFUTED")) agg = "REFUTED";
        else if (sr.length && sr.every((s) => s.label === "SUPPORTED")) agg = "SUPPORTED";
        const conf = sr.length ? Math.min(...sr.map((s) => s.confidence)) : 0;
        const cited = [...new Set(sr.flatMap((s) => Object.keys(s.stances || {}).map(Number)))].filter((i) => ev[i]);
        const evStrength = ev.length ? (cited.length ? Math.min(0.99, 0.5 + 0.45 * (cited.reduce((a, i) => a + ev[i].credibility, 0) / cited.length)) : 0.35) : 0;
        return {
          claim: c.claim, lang, label: agg, confidence: conf,
          explanation: ver?.explanation || "", share_text: ver?.share_text || "",
          subclaims: sr, evidence: ev, evidence_strength: Math.round(evStrength * 1000) / 1000,
        };
      }));
      return jsonResp(200, { results });
    }
    return jsonResp(404, { error: "Unknown endpoint" });
  } catch (err) {
    return jsonResp(500, { error: err.message || "Verification failed." });
  }
};

export const config = { path: "/api/*" };
