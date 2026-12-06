/* Admin console: users, manual price, provider refresh. */
(function () {
  "use strict";

  async function loadUsers(q) {
    const users = await window.gt.api.get("/api/admin/users" + (q ? "?q=" + encodeURIComponent(q) : ""));
    const body = document.getElementById("users-body");
    body.innerHTML = users.map(function (u) {
      return '<tr><td>' + u.name + '</td><td>' + u.email + '</td>' +
        '<td>' + new Date(u.created_at).toLocaleDateString() + '</td>' +
        '<td><span class="status ' + (u.active ? "active" : "disabled") + '"><span class="dot"></span>' +
        (u.active ? "active" : "disabled") + '</span></td>' +
        '<td>' + (u.is_admin ? '<span class="status triggered">admin</span>' : "-") + '</td>' +
        '<td class="num"><button class="btn btn-sm" data-toggle="' + u.id + '">' +
        (u.active ? "Disable" : "Enable") + '</button> ' +
        '<button class="btn btn-sm btn-danger" data-del="' + u.id + '">Delete</button></td></tr>';
    }).join("") || '<tr><td colspan="6" class="muted">No users match.</td></tr>';
    body.querySelectorAll("[data-toggle]").forEach(function (b) {
      b.addEventListener("click", async function () {
        await window.gt.api.post("/api/admin/users/" + b.dataset.toggle + "/toggle", {});
        loadUsers(document.getElementById("user-search").value);
        window.toast("User updated.", "success");
      });
    });
    body.querySelectorAll("[data-del]").forEach(function (b) {
      b.addEventListener("click", async function () {
        if (!confirm("Delete this user and their data?")) return;
        try {
          await window.gt.api.del("/api/admin/users/" + b.dataset.del);
          loadUsers(document.getElementById("user-search").value);
          window.toast("User deleted.", "success");
        } catch (e) { window.toast(e.message, "error"); }
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (!document.getElementById("users-body")) return;
    loadUsers("");
    const search = document.getElementById("user-search");
    let timer = null;
    search.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () { loadUsers(search.value); }, 250);
    });
    const form = document.getElementById("price-form");
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      try {
        await window.gt.api.post("/api/admin/prices", { price_24k: form.price_24k.value });
        window.toast("Manual price saved.", "success");
      } catch (err) { window.toast(err.message, "error"); }
    });
    const refresh = document.getElementById("admin-refresh");
    if (refresh) refresh.addEventListener("click", async function () {
      try {
        await window.gt.api.post("/api/prices/refresh", {});
        window.toast("Provider refresh triggered.", "success");
      } catch (e) { window.toast(e.message, "error"); }
    });
  });
})();
