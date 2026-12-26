// Dashboard home page logic.

function renderRecentActivity(chain) {
  const tbody = document.getElementById("recentActivityBody");
  if (!tbody) return;

  const rows = [...chain].reverse().slice(0, 6);
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-cell">لا توجد عمليات مسجلة بعد</td></tr>`;
    return;
  }

  tbody.innerHTML = rows
    .map((b) => {
      const label = TX_LABELS[b.tx_type] || b.tx_type;
      const pillClass = TX_PILL_CLASSES[b.tx_type] || "tx-genesis";
      const rid = b.data.record_id || "غير متوفر";
      const ver = b.data.version ? `v${b.data.version}` : "غير متوفر";
      const issuer = b.data.approved_by || "النظام";
      const digest = shortHash(b.data.content_hash || b.block_hash);
      return `
        <tr>
          <td class="tabular"><strong>#${escapeHtml(b.index)}</strong></td>
          <td><span class="tx-pill ${pillClass}">${escapeHtml(label)}</span></td>
          <td class="mono">${escapeHtml(rid)}</td>
          <td class="tabular">${escapeHtml(ver)}</td>
          <td>${escapeHtml(issuer)}</td>
          <td class="mono">${escapeHtml(digest)}</td>
          <td class="muted-text">${escapeHtml(b.timestamp)}</td>
        </tr>`;
    })
    .join("");
}

onStateUpdate((data) => {
  const statBlocks = document.getElementById("statBlocks");
  if (statBlocks) {
    statBlocks.textContent = data.stats.blocks;
    document.getElementById("statRecords").textContent = data.stats.records;
    document.getElementById("statLocalFiles").textContent = data.stats.local_files;
    const stateEl = document.getElementById("statChainState");
    stateEl.textContent = data.chain_valid ? "سليمة" : "مكسورة";
    stateEl.className = `stat-value ${data.chain_valid ? "text-ok" : "text-bad"}`;
  }
  renderRecentActivity(data.chain || []);
});

document.addEventListener("DOMContentLoaded", () => {
  const seedBtn = document.getElementById("seedBtn");
  if (!seedBtn) return;

  seedBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/demo/seed", { method: "POST" });
    await refreshGlobalState();
    showBox(
      document.getElementById("homeMsg"),
      data.ok
        ? `<strong>${escapeHtml(data.message)}</strong>`
        : `<strong>تنبيه</strong> ${escapeHtml(data.error)}`,
      data.ok ? "ok" : "warn"
    );
  });
});
