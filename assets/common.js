// ============================================================
// Shared Utilities
// ============================================================

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function showToast(title, body, type = "success") {
  // Try CTFd's eventToast (user theme with Alpine)
  if (typeof CTFd !== "undefined" && CTFd._functions && CTFd._functions.events && typeof CTFd._functions.events.eventToast === "function") {
    try {
      CTFd._functions.events.eventToast({
        title: title,
        html: body,
      });
      return;
    } catch (e) {
      console.warn("eventToast failed:", e);
    }
  }

  // Try Alpine store directly (user theme)
  if (typeof Alpine !== "undefined" && Alpine.store) {
    try {
      Alpine.store("toast", { title: title, html: body });
      const toastEl = document.querySelector("[x-ref='toast']");
      if (toastEl) {
        const toast = new (window.Bootstrap?.Toast || window.bootstrap?.Toast)(toastEl, { autohide: false });
        toast.show();
        return;
      }
    } catch (e) {
      console.warn("Alpine toast failed:", e);
    }
  }

  // Try CTFd's ezToast (admin theme)
  if (typeof ezToast === "function") {
    try {
      ezToast({
        title: title,
        body: body,
        delay: 3000,
      });
      return;
    } catch (e) {
      console.warn("ezToast failed:", e);
    }
  }

  // Fallback: browser alert
  alert(`${title}: ${body}`);
}

function loadData(url) {
  return CTFd.fetch(url, {
    method: "GET",
    credentials: "same-origin",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
  }).then((r) => r.json());
}

function saveData(url, method, data) {
  return CTFd.fetch(url, {
    method,
    credentials: "same-origin",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(data),
  }).then((r) => r.json());
}

function deleteData(url) {
  return CTFd.fetch(url, {
    method: "DELETE",
    credentials: "same-origin",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
  }).then((r) => r.json());
}

function uploadFile(url, file, fieldName = "file") {
  const formData = new FormData();
  formData.append(fieldName, file);
  formData.append("nonce", CTFd.config.csrfNonce);
  return window.fetch(url, {
    method: "POST",
    credentials: "same-origin",
    body: formData,
  }).then((r) => r.json());
}
