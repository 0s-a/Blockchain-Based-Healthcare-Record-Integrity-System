// Version history and store-level off-chain read page logic.

async function readOffchain(recordId, version) {
  const data = await apiJson("/api/records/read", {
    method: "POST",
    body: {
      actor_id: getActiveActor(),
      record_id: recordId,
      version: Number(version),
    },
  });
  const box = document.getElementById("readResult");
  if (data.ok) {
    showBox(
      box,
      `<strong>تم السماح بالقراءة ${escapeHtml(getActiveActor())} السجل ${escapeHtml(recordId)} v${escapeHtml(version)}</strong>
       <pre>${escapeHtml(JSON.stringify(data.content, null, 2))}</pre>`,
      "ok"
    );
  } else {
    showBox(box, `<strong>مرفوض T7</strong> ${escapeHtml(data.error)}`, "err");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const loadBtn = document.getElementById("loadHistoryBtn");
  const bodyEl = document.getElementById("historyBody");
  if (!loadBtn || !bodyEl) return;

  // Event delegation avoids inline onclick handlers.
  bodyEl.addEventListener("click", (event) => {
    const btn = event.target.closest("button[data-action='read']");
    if (!btn) return;
    readOffchain(btn.dataset.recordId, btn.dataset.version);
  });

  loadBtn.addEventListener("click", async () => {
    const recordId = document.getElementById("historyRecordId").value.trim();
    const data = await apiJson(`/api/records/${encodeURIComponent(recordId)}/history`);
    if (!data.history.length) {
      bodyEl.innerHTML = `<tr><td colspan="6" class="empty-cell">لا يوجد سجل مسجل بالمعرّف ${escapeHtml(recordId)}</td></tr>`;
      return;
    }
    bodyEl.innerHTML = data.history
      .map(
        (item) => `
        <tr>
          <td class="tabular"><strong>v${escapeHtml(item.version)}</strong></td>
          <td class="tabular">#${escapeHtml(item.block_index)}</td>
          <td>${escapeHtml(item.approved_by)}</td>
          <td class="mono">${escapeHtml(shortHash(item.content_hash))}</td>
          <td class="muted-text">${escapeHtml(item.timestamp)}</td>
          <td>
            <button
              type="button"
              class="btn btn-small"
              data-action="read"
              data-record-id="${escapeHtml(item.record_id)}"
              data-version="${escapeHtml(item.version)}"
            >قراءة</button>
          </td>
        </tr>`
      )
      .join("");
  });
});
