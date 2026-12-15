// The browser page of Health Studio. It builds the form from the server's
// JSON schema, posts the metrics, and draws the assessment and the history.
// Each label of a metric, an indicator or a dimension comes from the server.

const TEXTS = {
  zh: {
    tagline: "输入身体指标，评估亚健康风险",
    formTitle: "身体指标",
    resultTitle: "评估结果",
    historyTitle: "历史记录",
    noResult: "填写左侧指标后点击“开始评估”。",
    noHistory: "还没有记录。",
    submit: "开始评估",
    optional: "选填",
    language: "English",
    disclaimer: "本工具仅用于健康自查，不是医学诊断，不能代替医生的意见。记录只保存在这台电脑上。",
    groups: { body: "体型", vitals: "体征测量（选填）", sleep: "睡眠", activity: "运动", mind: "压力与精力", lifestyle: "生活习惯" },
    levels: { healthy: "健康", mild_risk: "轻度亚健康风险", sub_health: "亚健康", see_doctor: "建议就医" },
    levelNotes: {
      healthy: "各项指标良好，请继续保持。",
      mild_risk: "部分指标偏离理想范围，请参考下面的建议进行调整。",
      sub_health: "多项指标不理想，存在明显的亚健康状态，请尽快调整生活方式。",
      see_doctor: "有指标超出临床界限，请咨询医生。",
    },
    alert: "超出临床界限：",
    missing: "未填写、未计分：",
    columns: ["指标", "数值", "得分", "建议"],
    historyColumns: ["时间", "总分", "结论"],
    errors: {
      missing: () => "请填写此项",
      greater_than_equal: (context) => `不能小于 ${context.ge}`,
      less_than_equal: (context) => `不能大于 ${context.le}`,
      int_from_float: () => "请填写整数",
      blood_pressure_incomplete: () => "收缩压和舒张压请同时填写，或者都留空。",
      blood_pressure_order: (context) => `收缩压（${context.systolic}）必须高于舒张压（${context.diastolic}）。`,
    },
  },
  en: {
    tagline: "Enter your health metrics to see your sub-health risk",
    formTitle: "Health metrics",
    resultTitle: "Assessment",
    historyTitle: "History",
    noResult: "Fill in the metrics and select “Assess”.",
    noHistory: "No records yet.",
    submit: "Assess",
    optional: "optional",
    language: "中文",
    disclaimer: "This tool is a wellness self-check. It is not a medical diagnosis and does not replace a doctor. Records stay on this computer.",
    groups: { body: "Body", vitals: "Measurements (optional)", sleep: "Sleep", activity: "Activity", mind: "Stress and energy", lifestyle: "Lifestyle" },
    levels: { healthy: "Healthy", mild_risk: "Mild sub-health risk", sub_health: "Sub-health", see_doctor: "See a doctor" },
    levelNotes: {
      healthy: "All indicators are good. Continue as you are.",
      mild_risk: "Some indicators are outside the ideal range. Follow the advice below.",
      sub_health: "Several indicators are poor. This is a clear sub-health state. Change your habits soon.",
      see_doctor: "An indicator is past a clinical limit. Speak to a doctor.",
    },
    alert: "Past a clinical limit: ",
    missing: "Not entered, not scored: ",
    columns: ["Indicator", "Value", "Score", "Advice"],
    historyColumns: ["Time", "Score", "Result"],
    errors: {
      missing: () => "Enter a value",
      greater_than_equal: (context) => `Must be ${context.ge} or more`,
      less_than_equal: (context) => `Must be ${context.le} or less`,
      int_from_float: () => "Enter a whole number",
      blood_pressure_incomplete: () => "Enter both the systolic and the diastolic blood pressure, or leave both empty.",
      blood_pressure_order: (context) => `The systolic blood pressure (${context.systolic}) must be higher than the diastolic blood pressure (${context.diastolic}).`,
    },
  },
};
const LEVEL_CLASSES = { healthy: "good", mild_risk: "watch", sub_health: "risk", see_doctor: "risk" };

let language = localStorage.getItem("language") || "zh";
let metricsSchema = null;
let latestRecord = null;
let assessedRecords = [];

const texts = () => TEXTS[language];
const localize = (label) => label[language];
const escapeHtml = (value) =>
  String(value).replace(/[&<>"']/g, (character) => `&#${character.charCodeAt(0)};`);

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) {
    throw Object.assign(new Error(`${url} returned ${response.status}`), { body });
  }
  return body;
}

function renderForm() {
  const form = document.getElementById("metrics-form");
  const enteredValues = Object.fromEntries(new FormData(form));
  // The starting values: the person's last record. With no record, each required
  // metric starts at its example, and an optional metric starts empty so that an
  // invented measurement is never scored.
  const lastMetrics = assessedRecords.at(-1)?.metrics;
  const required = new Set(metricsSchema.required);
  const fieldsByGroup = {};
  for (const [name, field] of Object.entries(metricsSchema.properties)) {
    (fieldsByGroup[field.group] ||= []).push([name, field]);
  }
  form.innerHTML =
    Object.entries(fieldsByGroup)
      .map(([group, fields]) => {
        const inputs = fields
          .map(([name, field]) => {
            // An optional field is `anyOf: [number, null]` in the schema; the limits are in the number branch.
            const limits = field.anyOf ? field.anyOf.find((branch) => branch.type !== "null") : field;
            const title = language === "zh" ? field.title_zh : field.title;
            const unit = language === "zh" ? field.unit_zh : field.unit;
            const hint = required.has(name) ? "" : ` <span class="optional">(${texts().optional})</span>`;
            const step = limits.type === "integer" ? 1 : 0.1;
            const exampleValue = required.has(name) ? field.example : "";
            const startValue = enteredValues[name] ?? (lastMetrics ? lastMetrics[name] : exampleValue);
            return `<label><span>${escapeHtml(title)}${unit ? ` (${escapeHtml(unit)})` : ""}${hint}</span>
              <input name="${name}" type="number" inputmode="decimal" step="${step}"
                min="${limits.minimum}" max="${limits.maximum}" ${required.has(name) ? "required" : ""}
                placeholder="${field.example}" value="${escapeHtml(startValue ?? "")}"></label>`;
          })
          .join("");
        return `<fieldset><legend>${texts().groups[group]}</legend><div class="fields">${inputs}</div></fieldset>`;
      })
      .join("") + `<button class="primary" type="submit">${texts().submit}</button>`;
}

function renderGauge(score, levelClass) {
  const circumference = 2 * Math.PI * 52;
  return `<svg class="gauge ${levelClass}" viewBox="0 0 120 120" role="img" aria-label="${score}">
    <circle cx="60" cy="60" r="52" fill="none" stroke="var(--border)" stroke-width="10"/>
    <circle cx="60" cy="60" r="52" fill="none" stroke="currentColor" stroke-width="10" stroke-linecap="round"
      stroke-dasharray="${(score / 100) * circumference} ${circumference}" transform="rotate(-90 60 60)"/>
    <text x="60" y="70" text-anchor="middle">${Math.round(score)}</text></svg>`;
}

function renderResult() {
  const container = document.getElementById("result");
  if (!latestRecord) {
    container.innerHTML = `<p class="muted">${texts().noResult}</p>`;
    return;
  }
  const assessment = latestRecord.assessment;
  const levelClass = LEVEL_CLASSES[assessment.risk_level];
  const alerts = assessment.indicators.filter((indicator) => indicator.is_past_clinical_limit);
  const alertHtml = alerts.length
    ? `<p class="alert">${texts().alert}${alerts
        .map((indicator) => `${escapeHtml(localize(indicator.label))} ${indicator.value} ${escapeHtml(indicator.unit)}`)
        .join("; ")}</p>`
    : "";
  const dimensionHtml = assessment.dimensions
    .map((dimension) => {
      const dimensionClass = dimension.score >= 85 ? "good" : dimension.score >= 60 ? "watch" : "risk";
      return `<div class="bar-row ${dimensionClass}"><span>${escapeHtml(localize(dimension.label))}</span>
        <div class="bar"><span style="width:${dimension.score}%"></span></div>
        <span class="score">${Math.round(dimension.score)}</span></div>`;
    })
    .join("");
  const indicatorHtml = assessment.indicators
    .map(
      (indicator) => `<tr><td>${escapeHtml(localize(indicator.label))}</td>
        <td class="number">${indicator.value} ${escapeHtml(indicator.unit)}</td>
        <td class="number ${indicator.status}">${Math.round(indicator.score)}</td>
        <td>${indicator.status === "good" ? "" : escapeHtml(localize(indicator.advice))}</td></tr>`
    )
    .join("");
  const missingHtml = assessment.missing_indicators.length
    ? `<p class="muted">${texts().missing}${assessment.missing_indicators.map((label) => escapeHtml(localize(label))).join("、")}</p>`
    : "";
  const [indicatorColumn, valueColumn, scoreColumn, adviceColumn] = texts().columns;
  container.innerHTML = `
    <div class="summary">${renderGauge(assessment.overall_score, levelClass)}
      <div><p class="level ${levelClass}">${texts().levels[assessment.risk_level]}</p>
      <p class="muted">${texts().levelNotes[assessment.risk_level]}</p></div></div>
    ${alertHtml}${dimensionHtml}
    <div class="table-scroll"><table><thead><tr><th>${indicatorColumn}</th><th>${valueColumn}</th>
      <th>${scoreColumn}</th><th>${adviceColumn}</th></tr></thead><tbody>${indicatorHtml}</tbody></table></div>
    ${missingHtml}`;
}

function renderTrend() {
  if (assessedRecords.length < 2) return "";
  const width = 600, height = 120, margin = 12;
  const stepX = (width - 2 * margin) / (assessedRecords.length - 1);
  const points = assessedRecords.map((record, index) => {
    const y = height - margin - (record.assessment.overall_score / 100) * (height - 2 * margin);
    return `${margin + index * stepX},${y}`;
  });
  return `<svg class="trend" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none">
    <polyline points="${points.join(" ")}" fill="none" stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
}

function renderHistory() {
  const container = document.getElementById("history");
  if (!assessedRecords.length) {
    container.innerHTML = `<p class="muted">${texts().noHistory}</p>`;
    return;
  }
  const rows = [...assessedRecords]
    .reverse()
    .map((record) => {
      const level = record.assessment.risk_level;
      return `<tr><td>${new Date(record.recorded_at).toLocaleString(language)}</td>
        <td class="number">${Math.round(record.assessment.overall_score)}</td>
        <td class="${LEVEL_CLASSES[level]}">${texts().levels[level]}</td></tr>`;
    })
    .join("");
  const [timeColumn, scoreColumn, resultColumn] = texts().historyColumns;
  container.innerHTML = `${renderTrend()}<div class="table-scroll"><table><thead><tr><th>${timeColumn}</th>
    <th>${scoreColumn}</th><th>${resultColumn}</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function renderPage() {
  document.documentElement.lang = language;
  document.getElementById("language-button").textContent = texts().language;
  for (const element of document.querySelectorAll("[data-text]")) {
    element.textContent = texts()[element.dataset.text];
  }
  renderForm();
  renderResult();
  renderHistory();
}

function showFormError(message) {
  const element = document.getElementById("form-error");
  element.textContent = message;
  element.hidden = !message;
}

async function submitMetrics(event) {
  event.preventDefault();
  // An empty input is a metric that the person did not enter: it is not sent.
  const metrics = Object.fromEntries(
    [...new FormData(event.target)].filter(([, value]) => value !== "").map(([name, value]) => [name, Number(value)])
  );
  try {
    latestRecord = await fetchJson("/api/assessments", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(metrics),
    });
  } catch (error) {
    if (!error.body) throw error;
    // The server refused the metrics. Show each broken rule beside the name of its field.
    const details = Array.isArray(error.body.detail) ? error.body.detail : [{ loc: [], msg: error.body.detail }];
    showFormError(
      details
        .map((detail) => {
          const field = metricsSchema.properties[detail.loc[1]];
          const fieldTitle = field ? (language === "zh" ? field.title_zh : field.title) + ": " : "";
          // The server's text is English. Use the page's text for a known error type.
          const translate = texts().errors[detail.type];
          return fieldTitle + (translate ? translate(detail.ctx ?? {}) : detail.msg);
        })
        .join("\n")
    );
    return;
  }
  showFormError("");
  assessedRecords.push(latestRecord);
  renderResult();
  renderHistory();
}

async function startPage() {
  document.getElementById("metrics-form").addEventListener("submit", submitMetrics);
  document.getElementById("language-button").addEventListener("click", () => {
    language = language === "zh" ? "en" : "zh";
    localStorage.setItem("language", language);
    renderPage();
  });
  [metricsSchema, assessedRecords] = await Promise.all([
    fetchJson("/api/metrics-schema"),
    fetchJson("/api/assessments"),
  ]);
  latestRecord = assessedRecords.at(-1) ?? null;
  renderPage();
}

startPage();
