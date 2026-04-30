const form = document.getElementById("query-form");
const providerBadge = document.getElementById("provider-badge");
const statusLine = document.getElementById("status-line");
const summaryCard = document.getElementById("summary-card");
const companyCard = document.getElementById("company-card");
const recommendationCard = document.getElementById("recommendation-card");
const marketCard = document.getElementById("market-card");
const newsCard = document.getElementById("news-card");
const sampleButton = document.getElementById("load-sample");

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "N/A";
  }
  return new Intl.NumberFormat("vi-VN", {
    maximumFractionDigits: digits,
  }).format(Number(value));
}

function formatPercent(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "N/A";
  }
  return `${formatNumber(Number(value), 2)}%`;
}

function stanceTone(stance) {
  if (stance === "bullish") {
    return "pill";
  }
  if (stance === "cautious") {
    return "pill danger";
  }
  return "pill warn";
}

function sentimentTone(label) {
  if (label === "positive") {
    return "pill";
  }
  if (label === "negative") {
    return "pill danger";
  }
  return "pill warn";
}

function lastOf(list, key) {
  if (!Array.isArray(list) || list.length === 0) {
    return null;
  }
  return list[list.length - 1][key];
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Request failed: ${response.status}`);
  }
  return data;
}

async function loadProvider() {
  try {
    const health = await fetchJson("/health");
    providerBadge.textContent = `${health.provider} provider`;
  } catch {
    providerBadge.textContent = "Provider unknown";
  }
}

function renderAnswer(data) {
  const profile = data.evidence.company_profile || {};
  const latestClose = data.evidence.latest_close || {};
  const indicators = data.evidence.indicators || {};
  const recommendation = data.recommendation || {};
  const news = Array.isArray(data.evidence.news) ? data.evidence.news : [];
  const latestSma = lastOf(indicators.sma || [], "sma");
  const latestRsi = lastOf(indicators.rsi || [], "rsi");

  summaryCard.classList.remove("empty");
  companyCard.classList.remove("empty");
  recommendationCard.classList.remove("empty");
  marketCard.classList.remove("empty");
  newsCard.classList.remove("empty");

  summaryCard.innerHTML = `
    <div class="pill-row">
      <span class="${stanceTone(recommendation.stance)}">${escapeHtml(recommendation.stance || "neutral")}</span>
      <span class="pill warn">${escapeHtml(recommendation.confidence || "low")} confidence</span>
      <span class="pill">Ticker ${escapeHtml(data.ticker)}</span>
    </div>
    <strong>${escapeHtml(data.answer)}</strong>
  `;

  companyCard.innerHTML = `
    <div class="pill-row">
      <span class="pill">${escapeHtml(profile.exchange || "N/A")}</span>
      <span class="pill warn">${escapeHtml(profile.industry || "N/A")}</span>
    </div>
    <strong>${escapeHtml(profile.company_name || data.ticker)}</strong>
    <p>${escapeHtml(profile.description || "Chua co mo ta doanh nghiep.")}</p>
    <ul class="list">
      ${(profile.risk_notes || []).map((note) => `<li>${escapeHtml(note)}</li>`).join("")}
    </ul>
  `;

  recommendationCard.innerHTML = `
    <div class="pill-row">
      <span class="${stanceTone(recommendation.stance)}">${escapeHtml(recommendation.stance || "neutral")}</span>
      <span class="pill warn">${escapeHtml(recommendation.confidence || "low")}</span>
    </div>
    <strong>Ly do chinh</strong>
    <ul class="list">
      ${(recommendation.reasons || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
    </ul>
    <strong>Rui ro can theo doi</strong>
    <ul class="list">
      ${(recommendation.risks || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
    </ul>
    <p>${escapeHtml(recommendation.disclaimer || "")}</p>
  `;

  marketCard.innerHTML = `
    <div class="metric-grid">
      <div class="metric">
        <span>Latest close</span>
        <strong>${formatNumber(latestClose.close, 0)}</strong>
      </div>
      <div class="metric">
        <span>Volume</span>
        <strong>${formatNumber(latestClose.volume, 0)}</strong>
      </div>
      <div class="metric">
        <span>Latest SMA</span>
        <strong>${formatNumber(latestSma, 2)}</strong>
      </div>
      <div class="metric">
        <span>Latest RSI</span>
        <strong>${formatNumber(latestRsi, 2)}</strong>
      </div>
    </div>
  `;

  newsCard.innerHTML = `
    <div class="news-list">
      ${news
        .map(
          (item) => `
            <article class="news-item">
              <div class="pill-row">
                <span class="${sentimentTone(item.sentiment_label)}">${escapeHtml(item.sentiment_label)}</span>
                <span class="pill warn">score ${formatNumber(item.sentiment_score, 2)}</span>
              </div>
              <h3>${escapeHtml(item.title)}</h3>
              <p>${escapeHtml(item.summary || "")}</p>
              <div class="news-meta">
                <span>${escapeHtml(item.published_at || "")}</span>
                <a href="${escapeHtml(item.source_url || "#")}" target="_blank" rel="noreferrer">Nguon</a>
              </div>
            </article>
          `,
        )
        .join("")}
    </div>
  `;
}

async function runAnalysis(event) {
  event?.preventDefault();
  const payload = Object.fromEntries(new FormData(form).entries());
  payload.window_size = Number(payload.window_size || 14);

  statusLine.textContent = `Dang phan tich ${payload.ticker.toUpperCase()}...`;

  try {
    const data = await fetchJson("/agent/answer", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    statusLine.textContent = `Da cap nhat ket qua cho ${payload.ticker.toUpperCase()}.`;
    renderAnswer(data);
  } catch (error) {
    statusLine.textContent = "Khong lay duoc ket qua.";
    summaryCard.classList.remove("empty");
    summaryCard.innerHTML = `<strong>${escapeHtml(error.message)}</strong>`;
  }
}

sampleButton.addEventListener("click", () => {
  form.elements.ticker.value = "FPT";
  form.elements.start.value = "2026-01-01";
  form.elements.end.value = "2026-03-31";
  form.elements.window_size.value = "14";
  form.elements.question.value = "Danh gia nhanh FPT trong 3 thang gan nhat";
  runAnalysis();
});

form.addEventListener("submit", runAnalysis);
loadProvider();
