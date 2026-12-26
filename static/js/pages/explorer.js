// Blockchain explorer and chain integrity validation page logic.

function renderChain(container, chain) {
  if (!container) return;

  container.innerHTML = chain
    .map((b) => {
      const label = TX_LABELS[b.tx_type] || b.tx_type;
      const pillClass = TX_PILL_CLASSES[b.tx_type] || "tx-genesis";
      return `
      <div class="block-card ${b.index === 0 ? "block-genesis" : ""}">
        <div class="block-head">
          <span class="block-title">الكتلة #${escapeHtml(b.index)}</span>
          <span class="tx-pill ${pillClass}">${escapeHtml(label)}</span>
        </div>
        <div class="block-meta"><strong>الوقت</strong> ${escapeHtml(b.timestamp)}</div>
        <div class="block-meta"><strong>previous_hash</strong> <span class="mono">${escapeHtml(shortHash(b.previous_hash))}</span></div>
        <div class="block-meta"><strong>block_hash</strong> <span class="mono">${escapeHtml(shortHash(b.block_hash))}</span></div>
        <pre class="block-data">${escapeHtml(JSON.stringify(b.data, null, 2))}</pre>
      </div>`;
    })
    .join("");
}

onStateUpdate((data) => {
  const container = document.getElementById("chainContainer");
  if (container) renderChain(container, data.chain || []);
});

document.addEventListener("DOMContentLoaded", () => {
  const validateBtn = document.getElementById("validateChainBtn");
  const tamperBtn = document.getElementById("tamperChainBtn");
  if (!validateBtn || !tamperBtn) return;

  const msgBox = document.getElementById("chainValidationMsg");

  validateBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/chain/validate");
    updateChainBadge(data.chain_valid, data.info);
    showBox(
      msgBox,
      `<strong>${data.chain_valid ? "السلسلة سليمة" : "انكسار في السلسلة"}</strong> ${escapeHtml(data.info.reason)}`,
      data.chain_valid ? "ok" : "err"
    );
  });

  tamperBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/chain/tamper", { method: "POST" });
    if (data.ok) {
      updateChainBadge(data.chain_valid, data.info);
      renderChain(document.getElementById("chainContainer"), data.chain);
      showBox(msgBox, `<strong>${escapeHtml(data.message)}</strong><br>${escapeHtml(data.info.reason)}`, "err");
    } else {
      showBox(msgBox, escapeHtml(data.error), "warn");
    }
  });
});
