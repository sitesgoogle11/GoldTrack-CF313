/* The three calculators: gold value, budget, profit. */
(function () {
  "use strict";
  function val(id) { const el = document.getElementById(id); return el ? el.value : ""; }

  async function runValue() {
    const err = document.getElementById("value-error");
    if (err) err.textContent = "";
    try {
      const d = await window.gt.api.post("/api/calc/value", {
        karat: val("value-karat"), weight: val("value-weight"),
        making_pct: val("value-making"), fees: val("value-fees")
      });
      document.getElementById("value-result").style.display = "grid";
      document.getElementById("value-total").textContent = window.fmtEGP(d.total);
      document.getElementById("value-gold").textContent = window.fmtEGP(d.gold_value);
      document.getElementById("value-price").textContent = window.fmtEGP(d.price);
      document.getElementById("value-making-out").textContent = window.fmtEGP(d.making);
      document.getElementById("value-fees-out").textContent = window.fmtEGP(d.fees);
      document.getElementById("value-weight-out").textContent = d.weight.toFixed(2) + " g";
      const pound = document.getElementById("value-pound");
      if (pound) pound.textContent = d.pound_equivalent ? d.pound_equivalent.toFixed(3) + " gold pounds" : "-";
    } catch (e) { if (err) err.textContent = e.message; }
  }

  async function runBudget() {
    const err = document.getElementById("budget-error");
    if (err) err.textContent = "";
    try {
      const d = await window.gt.api.post("/api/calc/budget", {
        karat: val("budget-karat"), budget: val("budget-amount"), making_pct: val("budget-making")
      });
      document.getElementById("budget-result").style.display = "grid";
      window.countUp(document.getElementById("budget-grams"), d.grams_after, 2, " g");
      document.getElementById("budget-before").textContent = d.grams_before.toFixed(2) + " g";
      document.getElementById("budget-after").textContent = d.grams_after.toFixed(2) + " g";
      document.getElementById("budget-price").textContent = window.fmtEGP(d.price);
      const pound = document.getElementById("budget-pound");
      if (pound) pound.textContent = d.pounds_equivalent ? d.pounds_equivalent.toFixed(3) + " gold pounds" : "-";
    } catch (e) { if (err) err.textContent = e.message; }
  }

  async function runProfit() {
    const err = document.getElementById("profit-error");
    if (err) err.textContent = "";
    try {
      const d = await window.gt.api.post("/api/calc/profit", {
        karat: val("profit-karat"), weight: val("profit-weight"),
        buy_price: val("profit-buy"), fees: val("profit-fees")
      });
      document.getElementById("profit-result").style.display = "grid";
      const p = document.getElementById("profit-value");
      p.textContent = (d.profit >= 0 ? "+" : "") + window.fmtEGP(d.profit);
      p.className = d.profit >= 0 ? "up" : "down";
      const pc = document.getElementById("profit-pct");
      pc.textContent = (d.pct >= 0 ? "+" : "") + d.pct.toFixed(2) + "%";
      pc.className = d.pct >= 0 ? "up" : "down";
      document.getElementById("profit-investment").textContent = window.fmtEGP(d.investment);
      document.getElementById("profit-current").textContent = window.fmtEGP(d.current);
      document.getElementById("profit-price").textContent = window.fmtEGP(d.price);
    } catch (e) { if (err) err.textContent = e.message; }
  }

  document.addEventListener("DOMContentLoaded", function () {
    const valueForm = document.getElementById("value-form");
    if (valueForm) {
      valueForm.addEventListener("submit", function (e) { e.preventDefault(); runValue(); });
      window.gt.bindUnitPicker("value-unit", "value-weight", "value-karat");
      const unitSelect = document.getElementById("value-unit");
      if (unitSelect) unitSelect.addEventListener("change", runValue);
      const weightInput = document.getElementById("value-weight");
      if (weightInput) weightInput.addEventListener("input", function () {
        if (unitSelect) unitSelect.value = "";
      });
      runValue();
    }
    const budgetForm = document.getElementById("budget-form");
    if (budgetForm) {
      budgetForm.addEventListener("submit", function (e) { e.preventDefault(); runBudget(); });
      runBudget();
    }
    const profitForm = document.getElementById("profit-form");
    if (profitForm) {
      profitForm.addEventListener("submit", function (e) { e.preventDefault(); runProfit(); });
      runProfit();
    }
    document.querySelectorAll("[data-making-preset]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const input = document.getElementById("value-making");
        if (!input) return;
        input.value = btn.dataset.makingPreset;
        document.querySelectorAll("[data-making-preset]").forEach(function (b) {
          b.classList.toggle("btn-gold", b === btn);
        });
        runValue();
      });
    });
    document.querySelectorAll("[data-tool-tab]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        document.querySelectorAll("[data-tool-tab]").forEach(function (b) { b.classList.toggle("active", b === btn); });
        document.querySelectorAll("[data-tool-panel]").forEach(function (p) {
          p.style.display = p.dataset.toolPanel === btn.dataset.toolTab ? "block" : "none";
        });
      });
    });
  });
})();
