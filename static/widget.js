/**
 * Embeddable Lead-Capture Widget
 * -------------------------------
 * Usage on a customer site:
 *
 *   <script src="http://localhost:8000/widget.js?id=WIDGET_ID"></script>
 *
 * This script:
 *   1. Reads its own <script> tag to find the widget id and the API origin.
 *   2. Fetches the widget's public config from GET /widgets/{id}/config
 *   3. Renders a small popup/signup form styled with the widget's config.
 *   4. Submits form data to POST /submissions (including a hidden honeypot
 *      field for spam protection).
 */
(function () {
  "use strict";

  function getCurrentScript() {
    return (
      document.currentScript ||
      (function () {
        var scripts = document.getElementsByTagName("script");
        return scripts[scripts.length - 1];
      })()
    );
  }

  var scriptEl = getCurrentScript();
  var scriptUrl = new URL(scriptEl.src, window.location.href);
  var widgetId = scriptUrl.searchParams.get("id");
  var apiOrigin = scriptUrl.origin;

  if (!widgetId) {
    console.error("[widget.js] Missing ?id=WIDGET_ID in embed script tag.");
    return;
  }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      if (key === "style") {
        Object.assign(node.style, attrs.style);
      } else {
        node.setAttribute(key, attrs[key]);
      }
    });
    (children || []).forEach(function (child) {
      node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    });
    return node;
  }

  function renderWidget(config) {
    var container = el("div", {
      id: "embeddable-widget-" + widgetId,
      style: {
        position: "fixed",
        bottom: "20px",
        right: "20px",
        width: "300px",
        padding: "20px",
        borderRadius: "12px",
        boxShadow: "0 4px 24px rgba(0,0,0,0.15)",
        background: "#ffffff",
        fontFamily: "sans-serif",
        zIndex: "999999",
      },
    });

    var closeBtn = el(
      "span",
      {
        style: {
          position: "absolute",
          top: "8px",
          right: "12px",
          cursor: "pointer",
          fontSize: "16px",
          color: "#999",
        },
      },
      ["\u00d7"]
    );
    closeBtn.addEventListener("click", function () {
      container.style.display = "none";
    });
    container.style.position = "fixed";
    container.appendChild(closeBtn);

    var title = el(
      "h3",
      { style: { margin: "0 0 8px 0", color: config.primary_color || "#4f46e5" } },
      [config.title || "Sign up"]
    );
    var description = el("p", { style: { margin: "0 0 12px 0", fontSize: "13px", color: "#555" } }, [
      config.description || "",
    ]);

    var form = el("form", { style: { display: "flex", flexDirection: "column", gap: "8px" } });

    (config.fields || ["email"]).forEach(function (fieldName) {
      var input = el("input", {
        type: fieldName === "email" ? "email" : "text",
        name: fieldName,
        placeholder: fieldName.charAt(0).toUpperCase() + fieldName.slice(1),
        required: "true",
        style: { padding: "8px", border: "1px solid #ddd", borderRadius: "6px" },
      });
      form.appendChild(input);
    });

    // Honeypot field: hidden from real users, bots tend to fill every input.
    var honeypotName = config.honeypot_field || "hp_website";
    var honeypot = el("input", {
      type: "text",
      name: honeypotName,
      tabindex: "-1",
      autocomplete: "off",
      style: {
        position: "absolute",
        left: "-9999px",
        width: "1px",
        height: "1px",
        opacity: "0",
      },
    });
    form.appendChild(honeypot);

    var statusMsg = el("div", { style: { fontSize: "12px", marginTop: "4px" } });

    var submitBtn = el(
      "button",
      {
        type: "submit",
        style: {
          marginTop: "6px",
          padding: "10px",
          border: "none",
          borderRadius: "6px",
          background: config.primary_color || "#4f46e5",
          color: "#fff",
          cursor: "pointer",
          fontWeight: "600",
        },
      },
      [config.submit_label || "Submit"]
    );
    form.appendChild(submitBtn);
    form.appendChild(statusMsg);

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var formData = new FormData(form);
      var data = {};
      var honeypotValue = "";
      formData.forEach(function (value, key) {
        if (key === honeypotName) {
          honeypotValue = value;
        } else {
          data[key] = value;
        }
      });

      submitBtn.disabled = true;
      statusMsg.textContent = "Sending...";
      statusMsg.style.color = "#555";

      fetch(config.submit_url || apiOrigin + "/submissions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          widget_id: widgetId,
          data: data,
          honeypot: honeypotValue,
        }),
      })
        .then(function (res) {
          return res.json().then(function (body) {
            return { ok: res.ok, body: body };
          });
        })
        .then(function (result) {
          submitBtn.disabled = false;
          if (result.ok && result.body.success) {
            statusMsg.style.color = "green";
            statusMsg.textContent = result.body.message || "Thanks!";
            form.reset();
          } else {
            statusMsg.style.color = "red";
            statusMsg.textContent = (result.body && result.body.detail) || "Something went wrong.";
          }
        })
        .catch(function () {
          submitBtn.disabled = false;
          statusMsg.style.color = "red";
          statusMsg.textContent = "Network error. Please try again.";
        });
    });

    container.appendChild(title);
    container.appendChild(description);
    container.appendChild(form);
    document.body.appendChild(container);
  }

  function init() {
    fetch(apiOrigin + "/widgets/" + widgetId + "/config")
      .then(function (res) {
        if (!res.ok) throw new Error("Failed to load widget config");
        return res.json();
      })
      .then(function (config) {
        if (config.active === false) return;
        renderWidget(config);
      })
      .catch(function (err) {
        console.error("[widget.js] " + err.message);
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
