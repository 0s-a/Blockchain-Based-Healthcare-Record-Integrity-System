// Record registration and version update page logic.

document.addEventListener("DOMContentLoaded", () => {
  const registerBtn = document.getElementById("registerBtn");
  const updateBtn = document.getElementById("updateBtn");
  if (!registerBtn || !updateBtn) return;

  const resultBox = document.getElementById("txResult");
  const readPayload = () => ({
    actor_id: getActiveActor(),
    record_id: document.getElementById("recordId").value.trim(),
    diagnosis: document.getElementById("diagnosis").value.trim(),
    prescription: document.getElementById("prescription").value.trim(),
    notes: document.getElementById("notes").value.trim(),
  });

  registerBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/records/register", { method: "POST", body: readPayload() });
    if (data.ok) {
      showBox(
        resultBox,
        `<strong>${escapeHtml(data.message)}</strong><br><span class="mono">SHA-256 ${escapeHtml(data.saved.content_hash)}</span>`,
        "ok"
      );
      await refreshGlobalState();
    } else {
      showBox(resultBox, `<strong>فشل التسجيل</strong> ${escapeHtml(data.error)}`, "err");
    }
  });

  updateBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/records/update", { method: "POST", body: readPayload() });
    if (data.ok) {
      showBox(
        resultBox,
        `<strong>${escapeHtml(data.message)}</strong><br><span class="mono">SHA-256 ${escapeHtml(data.saved.content_hash)}</span>`,
        "ok"
      );
      await refreshGlobalState();
    } else {
      showBox(resultBox, `<strong>تم رفض التحديث الحالة لم تتغير</strong> ${escapeHtml(data.error)}`, "err");
    }
  });
});
