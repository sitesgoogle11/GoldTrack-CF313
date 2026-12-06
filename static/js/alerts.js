/* Price alerts: create, toggle, delete. */
(function () {
  "use strict";

  function row(a) {
    return '<tr><td><span class="karat-pill">' + a.karat + 'K</span></td>' +
      '<td class="num">' + window.fmtEGP(a.target) + '</td>' +
      '<td>' + (a.condition === "above" ? "Goes above" : "Drops below") + '</td>' +
      '<td><span class="status ' + a.status + '"><span class="dot"></span>' + a.status + '</span></td>' +
      '<td>' + new Date(a.created_at).toLocaleDateString() + '</td>' +
      '<td class="num"><button class="btn btn-sm" data-toggle="' + a.id + '" data-status="' + a.status + '">' +
      (a.status === "disabled" ? "Enable" : "Disable") + '</button> ' +
      '<button class="btn btn-sm btn-danger" data-remove="' + a.id + '">Delete</button></td></tr>';
  }

  async function reload() {
    const items = await window.gt.api.get("/api/alerts");
    const body = document.getElementById("alerts-body");
    if (!body) return;
    body.innerHTML = items.length ? items.map(row).join("")
      : '<tr><td colspan="6" class="muted">No alerts yet. Create one and we will notify you when the price hits it.</td></tr>';
    body.querySelectorAll("[data-toggle]").forEach(function (b) {
      b.addEventListener("click", async function () {
        await window.gt.api.patch("/api/alerts/" + b.dataset.toggle,
          { status: b.dataset.status === "disabled" ? "active" : "disabled" });
        reload();
        window.toast("Alert updated.", "success");
      });
    });
    body.querySelectorAll("[data-remove]").forEach(function (b) {
      b.addEventListener("click", async function () {
        await window.gt.api.del("/api/alerts/" + b.dataset.remove);
        reload();
        window.toast("Alert deleted.", "success");
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("alert-form");
    if (!form) return;
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const err = document.getElementById("alert-error");
      err.textContent = "";
      try {
        await window.gt.api.post("/api/alerts", {
          karat: form.karat.value, target: form.target.value, condition: form.condition.value
        });
        form.reset();
        reload();
        window.toast("Alert created.", "success");
      } catch (e2) { err.textContent = e2.message; }
    });
    reload();
  });
})();
