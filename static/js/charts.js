/* History chart: real stored prices, range + karat switching. */
(function () {
  "use strict";
  let chart = null;
  let current = { karat: 21, days: 7 };

  function gradient(ctx, area) {
    if (!area) return "rgba(227,189,95,0.12)";
    const g = ctx.createLinearGradient(0, area.top, 0, area.bottom);
    g.addColorStop(0, "rgba(227,189,95,0.35)");
    g.addColorStop(1, "rgba(227,189,95,0.02)");
    return g;
  }

  async function load(karat, days) {
    current = { karat: karat, days: days };
    const data = await window.gt.api.get("/api/history?karat=" + karat + "&days=" + days);
    const canvas = document.getElementById("history-chart");
    if (!canvas) return;
    if (chart) chart.destroy();
    chart = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: {
        labels: data.labels,
        datasets: [{
          label: karat + "K price (EGP/g)",
          data: data.values,
          borderColor: "#e3bd5f",
          borderWidth: 2.4,
          pointRadius: 0,
          pointHoverRadius: 4,
          fill: true,
          backgroundColor: function (c) { return gradient(c.chart.ctx, c.chart.chartArea); },
          tension: 0.35
        }]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#15151a", borderColor: "rgba(227,189,95,.4)", borderWidth: 1,
            titleColor: "#f6f3ea", bodyColor: "#e3bd5f",
            callbacks: {
              label: function (c) {
                return Number(c.parsed.y).toLocaleString("en-US", { minimumFractionDigits: 2 }) + " EGP/g";
              }
            }
          }
        },
        scales: {
          x: { grid: { color: "rgba(255,255,255,.04)" }, ticks: { color: "#a19c8f", maxTicksLimit: 8, font: { size: 10 } } },
          y: { grid: { color: "rgba(255,255,255,.05)" }, ticks: { color: "#a19c8f", font: { size: 10 } } }
        }
      }
    });
    const s = data.stats || {};
    function set(id, value) { const el = document.getElementById(id); if (el) el.textContent = value; }
    set("stat-current", s.current ? window.fmtEGP(s.current) : "-");
    set("stat-high", s.high ? window.fmtEGP(s.high) : "-");
    set("stat-low", s.low ? window.fmtEGP(s.low) : "-");
    set("stat-avg", s.avg ? window.fmtEGP(s.avg) : "-");
    const chg = document.getElementById("stat-change");
    if (chg && s.change_pct !== undefined) {
      chg.textContent = (s.change_pct >= 0 ? "+" : "") + s.change_pct.toFixed(2) + "%";
      chg.className = s.change_pct >= 0 ? "up" : "down";
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    const host = document.getElementById("history-chart");
    if (host) {
      const startKarat = Number(host.dataset.karat || 21);
      const startDays = Number(host.dataset.days || 7);
      document.querySelectorAll("[data-range]").forEach(function (btn) {
        btn.classList.toggle("active", Number(btn.dataset.range) === startDays);
        btn.addEventListener("click", function () {
          document.querySelectorAll("[data-range]").forEach(function (b) { b.classList.toggle("active", b === btn); });
          const sel = document.getElementById("history-karat");
          load(Number(sel ? sel.value : startKarat), Number(btn.dataset.range));
        });
      });
      const karatSel = document.getElementById("history-karat");
      if (karatSel) {
        karatSel.value = String(startKarat);
        karatSel.addEventListener("change", function () { load(Number(karatSel.value), current.days); });
      }
      load(startKarat, startDays);
    }

    const mini = document.getElementById("mini-chart");
    if (mini) {
      window.gt.api.get("/api/history?karat=21&days=7").then(function (data) {
        new Chart(mini.getContext("2d"), {
          type: "line",
          data: { labels: data.labels, datasets: [{ data: data.values, borderColor: "#e3bd5f", borderWidth: 2, pointRadius: 0, fill: true, backgroundColor: "rgba(227,189,95,.12)", tension: 0.35 }] },
          options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { display: false }, y: { display: false } } }
        });
      });
    }
  });
})();
