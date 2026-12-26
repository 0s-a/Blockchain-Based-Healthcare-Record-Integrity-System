// Hash verification and local tamper simulation page logic.

document.addEventListener("DOMContentLoaded", () => {
  const verifyBtn = document.getElementById("verifyBtn");
  const tamperBtn = document.getElementById("tamperLocalBtn");
  if (!verifyBtn || !tamperBtn) return;

  const resultBox = document.getElementById("verifyResult");

  verifyBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/records/verify", {
      method: "POST",
      body: {
        record_id: document.getElementById("verifyRecordId").value.trim(),
        local_version: Number(document.getElementById("localVersion").value),
        onchain_version: Number(document.getElementById("onchainVersion").value),
      },
    });
    if (!data.ok) {
      showBox(resultBox, `<strong>خطأ</strong> ${escapeHtml(data.error)}`, "err");
      return;
    }
    const r = data.result;
    const kind = r.status === "MATCH" ? "ok" : r.status === "VERSION_MISMATCH" ? "warn" : "err";
    showBox(
      resultBox,
      `<strong>الحالة ${escapeHtml(r.status)}</strong> ${escapeHtml(r.message)}
       <div class="hash-compare">
         <div><strong>البصمة المحلية</strong> <span class="mono">${escapeHtml(r.local_hash || "غير متوفر")}</span></div>
         <div><strong>البصمة المسجلة On-chain</strong> <span class="mono">${escapeHtml(r.registered_hash || "غير متوفر")}</span></div>
       </div>`,
      kind
    );
  });

  tamperBtn.addEventListener("click", async () => {
    const data = await apiJson("/api/records/tamper", {
      method: "POST",
      body: {
        record_id: document.getElementById("verifyRecordId").value.trim(),
        version: Number(document.getElementById("localVersion").value),
      },
    });
    if (data.ok) {
      showBox(
        resultBox,
        `<strong>${escapeHtml(data.message)}</strong>
         <div class="hash-compare">
           <div><strong>البصمة الأصلية</strong> <span class="mono">${escapeHtml(data.info.original_hash)}</span></div>
           <div><strong>البصمة بعد العبث</strong> <span class="mono">${escapeHtml(data.info.tampered_hash)}</span></div>
         </div>`,
        "warn"
      );
    } else {
      showBox(resultBox, `<strong>خطأ</strong> ${escapeHtml(data.error)}`, "err");
    }
  });
});
