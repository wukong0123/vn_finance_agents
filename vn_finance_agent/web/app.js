const form = document.getElementById("query-form");
const providerBadge = document.getElementById("provider-badge");
const providerNote = document.getElementById("provider-note");
const statusLine = document.getElementById("status-line");
const summaryCard = document.getElementById("summary-card");
const companyCard = document.getElementById("company-card");
const recommendationCard = document.getElementById("recommendation-card");
const marketCard = document.getElementById("market-card");
const newsCard = document.getElementById("news-card");
const sampleButton = document.getElementById("load-sample");
const submitButton = document.getElementById("submit-button");
const submitLabel = document.getElementById("submit-label");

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
  return `${formatNumber(Number(value) * 100, 2)}%`;
}

function formatDateRange(range) {
  if (!range?.start || !range?.end) {
    return "N/A";
  }
  return `${escapeHtml(range.start)} - ${escapeHtml(range.end)}`;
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

function buildLinePath(points, width, height, padding) {
  if (!Array.isArray(points) || points.length === 0) {
    return "";
  }
  const values = points.map((point) => Number(point.value)).filter((value) => Number.isFinite(value));
  if (values.length === 0) {
    return "";
  }
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  return points
    .map((point, index) => {
      const x = padding + (index / Math.max(points.length - 1, 1)) * (width - padding * 2);
      const normalized = (Number(point.value) - min) / span;
      const y = height - padding - normalized * (height - padding * 2);
      return `${index === 0 ? "M" : "L"} ${x.toFixed(2)} ${y.toFixed(2)}`;
    })
    .join(" ");
}

function buildChartSvg(series, options = {}) {
  const width = options.width || 720;
  const height = options.height || 220;
  const padding = options.padding || 20;
  const gridLines = [0.2, 0.5, 0.8]
    .map((ratio) => {
      const y = (height * ratio).toFixed(2);
      return `<line x1="${padding}" y1="${y}" x2="${width - padding}" y2="${y}" class="chart-grid-line"></line>`;
    })
    .join("");

  const paths = series
    .map((item) => {
      const filteredPoints = item.points.filter((point) => point.value !== null && point.value !== undefined);
      const path = buildLinePath(filteredPoints, width, height, padding);
      if (!path) {
        return "";
      }
      return `<path d="${path}" fill="none" stroke="${item.color}" stroke-width="${item.strokeWidth || 3}" stroke-linecap="round" stroke-linejoin="round"></path>`;
    })
    .join("");

  return `
    <svg viewBox="0 0 ${width} ${height}" class="chart-svg" role="img" aria-label="Stock chart">
      ${gridLines}
      ${paths}
    </svg>
  `;
}

function chartLegend(items) {
  return `
    <div class="chart-legend">
      ${items
        .map(
          (item) => `
            <span class="legend-item">
              <span class="legend-dot" style="background:${item.color}"></span>
              ${escapeHtml(item.label)}
            </span>
          `,
        )
        .join("")}
    </div>
  `;
}

async function fetchJson(url, options = {}, timeoutMs = 45000) {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    const text = await response.text();
    let data;
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      throw new Error(`Server tra ve phan hoi khong hop le (${response.status}).`);
    }
    if (!response.ok) {
      throw new Error(data.error || `Request failed: ${response.status}`);
    }
    return data;
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error("Request qua thoi gian cho. Hay thu lai hoac rut gon khoang ngay.");
    }
    if (error.message === "Failed to fetch") {
      throw new Error("Khong ket noi duoc toi API. Kiem tra lai server `python -m vn_finance_agent`.");
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

function setLoading(isLoading) {
  submitButton.disabled = isLoading;
  sampleButton.disabled = isLoading;
  submitButton.classList.toggle("is-loading", isLoading);
  submitLabel.textContent = isLoading ? "Dang phan tich..." : "Phan tich ngay";
}

async function loadProvider() {
  try {
    const health = await fetchJson("/health", {}, 10000);
    providerBadge.textContent = `${health.provider} provider`;
    providerNote.textContent = health.provider_warning || "He thong san sang phuc vu truy van hien tai.";
  } catch (error) {
    providerBadge.textContent = "Provider unknown";
    providerNote.textContent = error.message;
  }
}

function renderAnswer(data) {
  const profile = data.evidence.company_profile || {};
  const latestClose = data.evidence.latest_close || {};
  const financialSummary = data.evidence.financial_summary || {};
  const priceHistory = Array.isArray(data.evidence.price_history) ? data.evidence.price_history : [];
  const indicators = data.evidence.indicators || {};
  const recommendation = data.recommendation || {};
  const news = Array.isArray(data.evidence.news) ? data.evidence.news : [];
  const latestSma = lastOf(indicators.sma || [], "sma");
  const latestRsi = lastOf(indicators.rsi || [], "rsi");
  const provider = data.evidence.provider || "unknown";
  const providerWarning = data.evidence.provider_warning || "";
  const latestRatio = Array.isArray(financialSummary.ratios) && financialSummary.ratios.length > 0 ? financialSummary.ratios[0] : {};

  const pricePoints = priceHistory.map((bar) => ({ label: bar.date, value: bar.close }));
  const smaPoints = (indicators.sma || []).map((point) => ({ label: point.date, value: point.sma }));
  const rsiPoints = (indicators.rsi || []).map((point) => ({ label: point.date, value: point.rsi }));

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
      <span class="pill">Provider ${escapeHtml(provider)}</span>
    </div>
    <strong>${escapeHtml(data.answer)}</strong>
    <div class="summary-grid">
      <div class="metric">
        <span>Khoang du lieu</span>
        <strong>${formatDateRange(data.evidence.time_range)}</strong>
      </div>
      <div class="metric">
        <span>Bien dong gia</span>
        <strong>${formatNumber(data.evidence.price_change_pct, 2)}%</strong>
      </div>
      <div class="metric">
        <span>Sentiment TB</span>
        <strong>${formatNumber(data.evidence.avg_sentiment, 2)}</strong>
      </div>
      <div class="metric">
        <span>Gia dong cua</span>
        <strong>${formatNumber(latestClose.close, 2)}</strong>
      </div>
    </div>
    ${providerWarning ? `<p class="inline-warning">${escapeHtml(providerWarning)}</p>` : ""}
  `;

  companyCard.innerHTML = `
    <div class="pill-row">
      <span class="pill">${escapeHtml(profile.exchange || "N/A")}</span>
      <span class="pill warn">${escapeHtml(profile.industry || "N/A")}</span>
      ${profile.website ? `<span class="pill">Website co san</span>` : ""}
    </div>
    <strong>${escapeHtml(profile.company_name || data.ticker)}</strong>
    <p>${escapeHtml(profile.description || "Chua co mo ta doanh nghiep.")}</p>
    <div class="section-title">Rui ro chinh</div>
    <ul class="list">
      ${(profile.risk_notes || []).map((note) => `<li>${escapeHtml(note)}</li>`).join("")}
    </ul>
  `;

  recommendationCard.innerHTML = `
    <div class="pill-row">
      <span class="${stanceTone(recommendation.stance)}">${escapeHtml(recommendation.stance || "neutral")}</span>
      <span class="pill warn">${escapeHtml(recommendation.confidence || "low")}</span>
    </div>
    <div class="section-title">Ly do chinh</div>
    <ul class="list">
      ${(recommendation.reasons || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
    </ul>
    <div class="section-title">Rui ro can theo doi</div>
    <ul class="list">
      ${(recommendation.risks || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
    </ul>
    <p>${escapeHtml(recommendation.disclaimer || "")}</p>
  `;

  marketCard.innerHTML = `
    <div class="metric-grid">
      <div class="metric">
        <span>Latest close</span>
        <strong>${formatNumber(latestClose.close, 2)}</strong>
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
      <div class="metric">
        <span>ROE</span>
        <strong>${formatPercent(latestRatio.roe)}</strong>
      </div>
      <div class="metric">
        <span>Debt / Equity</span>
        <strong>${formatNumber(latestRatio.debt_to_equity, 2)}</strong>
      </div>
    </div>
    <div class="chart-block">
      <div class="chart-head">
        <strong>Price and SMA</strong>
        <span>${escapeHtml(priceHistory[0]?.date || "")} - ${escapeHtml(priceHistory[priceHistory.length - 1]?.date || "")}</span>
      </div>
      ${chartLegend([
        { label: "Close", color: "#31c48d" },
        { label: "SMA", color: "#5ea6ff" },
      ])}
      ${buildChartSvg([
        { label: "Close", color: "#31c48d", points: pricePoints, strokeWidth: 3 },
        { label: "SMA", color: "#5ea6ff", points: smaPoints, strokeWidth: 2.5 },
      ])}
    </div>
    <div class="chart-block">
      <div class="chart-head">
        <strong>RSI</strong>
        <span>Window-following momentum</span>
      </div>
      ${chartLegend([{ label: "RSI", color: "#f59e0b" }])}
      ${buildChartSvg([{ label: "RSI", color: "#f59e0b", points: rsiPoints, strokeWidth: 2.5 }], {
        height: 150,
        padding: 18,
      })}
    </div>
    <div class="section-title">Tai chinh tom tat</div>
    <ul class="list">
      ${(financialSummary.income_highlights || [])
        .map((item) => `<li>${escapeHtml(item.label)} (${escapeHtml(item.period)}): ${formatNumber(item.value, 0)}</li>`)
        .join("")}
      ${(financialSummary.balance_highlights || [])
        .map((item) => `<li>${escapeHtml(item.label)} (${escapeHtml(item.period)}): ${formatNumber(item.value, 0)}</li>`)
        .join("")}
      ${(financialSummary.cashflow_highlights || [])
        .map((item) => `<li>${escapeHtml(item.label)} (${escapeHtml(item.period)}): ${formatNumber(item.value, 0)}</li>`)
        .join("")}
    </ul>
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
              <p>${escapeHtml(item.summary || "Chua co tom tat ngan tu nguon du lieu.")}</p>
              <div class="news-meta">
                <span>${escapeHtml(item.published_at || "")}</span>
                ${
                  item.source_url
                    ? `<a href="${escapeHtml(item.source_url)}" target="_blank" rel="noreferrer">Nguon</a>`
                    : `<span>${escapeHtml(item.source_name || "Nguon noi bo")}</span>`
                }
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

  setLoading(true);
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
    summaryCard.innerHTML = `<strong class="error-text">${escapeHtml(error.message)}</strong>`;
  } finally {
    setLoading(false);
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
