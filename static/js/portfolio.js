/* Portfolio: add / edit / delete holdings with live totals. */
(function () {
  "use strict";
  let editing = null;

  function fill(summary) {
    function set(id, value) { const el = document.getElementById(id); if (el) el.textContent = value; }
    set("pf-value", window.fmtEGP(summary.value));
    set("pf-investment", window.fmtEGP(summary.investment));
    set("pf-grams", summary.grams.toFixed(2) + " g");
    const p = document.getElementById("pf-profit");
    if (p) {
      p.textContent = (summary.profit >= 0 ? "+" : "") + window.fmtEGP(summary.profit) +
        " (" + (summary.pct >= 0 ? "+" : "") + summary.pct.toFixed(2) + "%)";
      p.className = summary.profit >= 0 ? "up" : "down";
    }
    const body = document.getElementById("pf-body");
    if (!body) return;
    if (!summary.rows.length) {
      body.innerHTML = '<tr><td colspan="8" class="muted">No holdings yet. Add your first gold item to start tracking.</td></tr>';
      return;
    }
    body.innerHTML = summary.rows.map(function (r) {
      return '<tr><td><span class="karat-pill">' + r.karat + 'K</span></td>' +
        '<td class="num">' + r.weight.toFixed(2) + ' g</td>' +
        '<td class="num">' + window.fmtEGP(r.purchase_price) + '</td>' +
        '<td>' + (r.purchase_date || "-") + '</td>' +
        '<td class="num">' + window.fmtEGP(r.investment) + '</td>' +
        '<td class="num">' + (r.value !== null ? window.fmtEGP(r.value) : "-") + '</td>' +
        '<td class="num ' + (r.profit >= 0 ? "up" : "down") + '">' +
          (r.profit !== null ? (r.profit >= 0 ? "+" : "") + window.fmtEGP(r.profit) : "-") + '</td>' +
        '<td class="num"><button class="btn btn-sm" data-edit="' + r.id + '">Edit</button> ' +
        '<button class="btn btn-sm btn-danger" data-delete="' + r.id + '">Delete</button></td></tr>';
    }).join("");
    body.querySelectorAll("[data-edit]").forEach(function (b) {
      b.addEventListener("click", function () { openModal(Number(b.dataset.edit)); });
    });
    body.querySelectorAll("[data-delete]").forEach(function (b) {
      b.addEventListener("click", async function () {
        if (!confirm("Delete this holding?")) return;
        try {
          const res = await window.gt.api.del("/api/portfolio/" + b.dataset.delete);
          window.__pfRows = res.summary.rows;
          fill(res.summary);
          window.toast("Holding deleted.", "success");
        } catch (e) { window.toast(e.message, "error"); }
      });
    });
  }

  function openModal(id) {
    editing = id || null;
    const modal = document.getElementById("holding-modal");
    document.getElementById("holding-title").textContent = id ? "Edit holding" : "Add a holding";
    const form = document.getElementById("holding-form");
    form.reset();
    const unitSelect = document.getElementById("h-unit");
    if (unitSelect) unitSelect.value = "";
    if (id) {
      const row = (window.__pfRows || []).find(function (r) { return r.id === id; });
      if (row) {
        form.karat.value = row.karat;
        form.weight.value = row.weight;
        form.purchase_price.value = row.purchase_price;
        form.fees.value = row.fees;
        form.purchase_date.value = row.purchase_date || "";
        form.note.value = row.note || "";
      }
    }
    modal.classList.add("open");
  }

  document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("holding-form");
    if (!form) return;
    window.gt.bindUnitPicker("h-unit", "h-weight", "h-karat");
    document.querySelectorAll("[data-add-holding]").forEach(function (b) {
      b.addEventListener("click", function () { openModal(null); });
    });
    document.querySelectorAll("[data-close-modal]").forEach(function (b) {
      b.addEventListener("click", function () { document.getElementById("holding-modal").classList.remove("open"); });
    });
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const payload = {
        karat: form.karat.value, weight: form.weight.value,
        purchase_price: form.purchase_price.value, fees: form.fees.value,
        purchase_date: form.purchase_date.value, note: form.note.value
      };
      try {
        const res = editing
          ? await window.gt.api.patch("/api/portfolio/" + editing, payload)
          : await window.gt.api.post("/api/portfolio", payload);
        window.__pfRows = res.summary.rows;
        fill(res.summary);
        document.getElementById("holding-modal").classList.remove("open");
        window.toast(editing ? "Holding updated." : "Holding added.", "success");
      } catch (err) {
        document.getElementById("holding-error").textContent = err.message;
      }
    });
    window.gt.api.get("/api/portfolio").then(function (s) {
      window.__pfRows = s.rows;
      fill(s);
    }).catch(function () {});
  });
})();
