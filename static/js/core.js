// Shared frontend helpers and global state refresh for the G2-P6 dashboard.

const TX_LABELS = {
  GENESIS: "كتلة التكوين",
  REGISTER_RECORD: "تسجيل سجل",
  UPDATE_RECORD: "اعتماد تحديث",
};

const TX_PILL_CLASSES = {
  GENESIS: "tx-genesis",
  REGISTER_RECORD: "tx-register",
  UPDATE_RECORD: "tx-update",
};

const stateListeners = [];

function onStateUpdate(fn) {
  stateListeners.push(fn);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function shortHash(value) {
  if (!value || value.length < 18) return value || "غير متوفر";
  return `${value.slice(0, 10)}...${value.slice(-8)}`;
}

function showBox(el, html, kind = "info") {
  if (!el) return;
  el.className = `result-box box-${kind}`;
  el.innerHTML = html;
}

async function apiJson(url, options = {}) {
  const config = { ...options };
  if (config.body && typeof config.body === "object") {
    config.headers = { "Content-Type": "application/json", ...(config.headers || {}) };
    config.body = JSON.stringify(config.body);
  }
  const res = await fetch(url, config);
  return res.json();
}

function getActiveActor() {
  const el = document.getElementById("currentActorInfo");
  return (el && el.dataset.actorId) || "";
}

function updateChainBadge(valid, info) {
  const badge = document.getElementById("chainBadge");
  if (!badge) return;

  if (valid) {
    badge.className = "badge badge-ok";
    badge.innerHTML = `<span class="dot dot-ok"></span><span>سليمة ${escapeHtml(info.blocks_checked || 1)} كتل</span>`;
  } else {
    badge.className = "badge badge-bad";
    badge.innerHTML = `<span class="dot dot-bad"></span><span>مكسورة #${escapeHtml(info.failed_index)}</span>`;
  }
}

function fillRecordSuggestions(recordIds) {
  const list = document.getElementById("recordIdList");
  if (!list) return;
  list.innerHTML = recordIds.map((id) => `<option value="${escapeHtml(id)}"></option>`).join("");
}

async function refreshGlobalState() {
  const data = await apiJson("/api/state");
  updateChainBadge(data.chain_valid, data.chain_info);
  fillRecordSuggestions(data.record_ids || []);
  for (const listener of stateListeners) {
    listener(data);
  }
  return data;
}

function initResetButton() {
  const btn = document.getElementById("resetBtn");
  if (!btn) return;

  btn.addEventListener("click", async () => {
    const data = await apiJson("/api/demo/reset", { method: "POST" });
    await refreshGlobalState();
    const target =
      document.getElementById("homeMsg") ||
      document.getElementById("txResult") ||
      document.getElementById("chainValidationMsg");
    if (target) showBox(target, `<strong>${escapeHtml(data.message)}</strong>`, "info");

    const historyBody = document.getElementById("historyBody");
    if (historyBody) {
      historyBody.innerHTML = `<tr><td colspan="6" class="empty-cell">لا توجد إصدارات معروضة</td></tr>`;
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initResetButton();
  refreshGlobalState();
});
