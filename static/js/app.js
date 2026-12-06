/* GoldTrack core front-end: theme, nav, toasts, API helper, live prices. */
(function () {
  "use strict";

  const api = {
    async call(path, options) {
      const res = await fetch(path, Object.assign({
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
      }, options || {}));
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) throw new Error(data.error || "Something went wrong. Please try again.");
      return data;
    },
    get(path) { return this.call(path); },
    post(path, body) { return this.call(path, { method: "POST", body: JSON.stringify(body || {}) }); },
    patch(path, body) { return this.call(path, { method: "PATCH", body: JSON.stringify(body || {}) }); },
    del(path) { return this.call(path, { method: "DELETE" }); }
  };
  window.gt = { api: api };

  /* theme */
  const stored = localStorage.getItem("gt-theme");
  if (stored) document.documentElement.dataset.theme = stored;
  function paintThemeIcons() {
    const light = document.documentElement.dataset.theme === "light";
    document.querySelectorAll("[data-theme-icon]").forEach(function (el) {
      el.textContent = light ? "☾" : "☀";
    });
  }
  window.toggleTheme = function () {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("gt-theme", next);
    paintThemeIcons();
  };

  /* toast */
  window.toast = function (message, tone) {
    let host = document.querySelector(".toast-host");
    if (!host) {
      host = document.createElement("div");
      host.className = "toast-host";
      document.body.appendChild(host);
    }
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = message;
    if (tone === "error") el.style.borderColor = "rgba(239,107,107,.5)";
    if (tone === "success") el.style.borderColor = "rgba(70,192,138,.5)";
    host.appendChild(el);
    setTimeout(function () { el.remove(); }, 4200);
  };

  /* formatting + count-up */
  window.fmtEGP = function (value, digits) {
    if (value === null || value === undefined || Number.isNaN(value)) return "-";
    const d = digits === undefined ? 2 : digits;
    return new Intl.NumberFormat("en-US", {
      minimumFractionDigits: d, maximumFractionDigits: d
    }).format(value) + " EGP";
  };
  window.countUp = function (el, target, digits, suffix) {
    const d = digits === undefined ? 2 : digits;
    const start = performance.now();
    function frame(now) {
      const p = Math.min(1, (now - start) / 700);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = (target * eased).toLocaleString("en-US", {
        minimumFractionDigits: d, maximumFractionDigits: d
      }) + (suffix || "");
      if (p < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  };

  /* standard bullion bar / gold pound picker: fills weight and karat */
  window.gt.bindUnitPicker = function (selectId, weightId, karatId) {
    const sel = document.getElementById(selectId);
    if (!sel) return;
    sel.addEventListener("change", function () {
      const opt = sel.options[sel.selectedIndex];
      if (!opt || !opt.dataset.grams) return;
      const w = document.getElementById(weightId);
      const k = document.getElementById(karatId);
      if (w) w.value = opt.dataset.grams;
      if (k) k.value = opt.dataset.karat;
      sel.dataset.picked = opt.value;
    });
  };

  /* live price refresh */
  window.refreshPrices = async function () {
    const data = await window.gt.api.post("/api/prices/refresh", {});
    document.querySelectorAll("[data-price-karat]").forEach(function (el) {
      const row = data.karats[el.dataset.priceKarat];
      if (!row || row.price === null) return;
      const valueEl = el.querySelector("[data-price-value]");
      if (valueEl) valueEl.textContent = row.price.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      const chip = el.querySelector("[data-price-chip]");
      if (chip) {
        const pct = row.percentage_change || 0;
        chip.className = "chip " + (pct > 0 ? "" : pct < 0 ? "down" : "flat");
        chip.textContent = (pct > 0 ? "▲ " : pct < 0 ? "▼ " : "• ") + Math.abs(pct).toFixed(2) + "%";
      }
    });
    const stamp = document.querySelector("[data-last-update]");
    if (stamp && data.updated_at) stamp.textContent = new Date(data.updated_at).toLocaleString();
    return data;
  };

  document.addEventListener("DOMContentLoaded", function () {
    paintThemeIcons();

    const toggle = document.querySelector(".nav-toggle");
    const links = document.querySelector(".nav-links");
    if (toggle && links) toggle.addEventListener("click", function () { links.classList.toggle("open"); });

    const bell = document.querySelector("[data-notif-bell]");
    const panel = document.querySelector("[data-notif-panel]");
    if (bell && panel) {
      bell.addEventListener("click", async function (e) {
        e.stopPropagation();
        panel.classList.toggle("open");
        if (panel.classList.contains("open") && panel.dataset.loaded !== "1") {
          try {
            const data = await window.gt.api.get("/api/notifications");
            panel.innerHTML = data.items.length
              ? data.items.map(function (n) {
                  return '<div class="notif ' + (n.is_read ? "" : "unread") + '"><b>' + n.title +
                    '</b><span>' + n.message + '</span></div>';
                }).join("")
              : '<div class="notif"><b>No notifications yet</b><span>Price and portfolio updates appear here.</span></div>';
            panel.dataset.loaded = "1";
            await window.gt.api.post("/api/notifications/read", {});
            const dot = bell.querySelector(".badge-dot");
            if (dot) dot.remove();
          } catch (err) {
            panel.innerHTML = '<div class="notif"><b>Could not load</b><span>' + err.message + '</span></div>';
          }
        }
      });
      document.addEventListener("click", function () { panel.classList.remove("open"); });
    }

    document.querySelectorAll(".reveal").forEach(function (el) {
      const io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) { entry.target.classList.add("in"); io.disconnect(); }
        });
      }, { threshold: 0.12 });
      io.observe(el);
    });

    const refreshBtn = document.querySelector("[data-refresh-prices]");
    if (refreshBtn) {
      refreshBtn.addEventListener("click", async function () {
        const original = refreshBtn.textContent;
        refreshBtn.disabled = true;
        refreshBtn.innerHTML = '<span class="spinner"></span> Refreshing';
        try {
          await window.refreshPrices();
          window.toast("Prices updated from the live feed.", "success");
        } catch (err) {
          window.toast(err.message, "error");
        } finally {
          refreshBtn.disabled = false;
          refreshBtn.textContent = original;
        }
      });
    }
  });
})();
