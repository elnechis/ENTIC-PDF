/* ENTIC-PDF — interacciones de la landing (sin dependencias externas). */
(function () {
  "use strict";

  /* ------------------------------------------------------------------
     Enlaces y versión configurables (assets/js/config.js)
     ------------------------------------------------------------------ */
  var defaults = {
    version: "1.0.1",
    repoUrl: "https://github.com/elnechis/ENTIC-PDF",
    releasesUrl: "https://github.com/elnechis/ENTIC-PDF/releases/latest",
    downloadUrl: "https://github.com/elnechis/ENTIC-PDF/releases/latest/download/ENTIC-PDF.exe",
    companyUrl: "https://enticsas.com",
    whatsappNumber: "573014068431",
    whatsappMessage: "Hola ENTIC, quiero información sobre ENTIC-PDF."
  };
  var userConfig = window.ENTIC_CONFIG || {};
  var cfg = {};
  Object.keys(defaults).forEach(function (key) {
    cfg[key] = userConfig[key] || defaults[key];
  });

  var repo = String(cfg.repoUrl).replace(/\/+$/, "");
  var links = {
    repo: repo,
    releases: cfg.releasesUrl,
    download: cfg.downloadUrl,
    issues: repo + "/issues",
    security: repo + "/blob/main/SECURITY.md",
    "license-file": repo + "/blob/main/LICENSE",
    "third-party": repo + "/blob/main/THIRD_PARTY_NOTICES.md",
    company: cfg.companyUrl,
    whatsapp: "https://wa.me/" + String(cfg.whatsappNumber).replace(/\D/g, "") +
      "?text=" + encodeURIComponent(cfg.whatsappMessage)
  };

  var linkNodes = document.querySelectorAll("[data-link]");
  Array.prototype.forEach.call(linkNodes, function (node) {
    var key = node.getAttribute("data-link");
    if (links[key]) node.setAttribute("href", links[key]);
  });

  var versionNodes = document.querySelectorAll("[data-version]");
  Array.prototype.forEach.call(versionNodes, function (node) {
    node.textContent = cfg.version;
  });

  /* ------------------------------------------------------------------
     Cabecera con sombra al hacer scroll
     ------------------------------------------------------------------ */
  var header = document.querySelector(".site-header");
  if (header) {
    var updateHeader = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    updateHeader();
    window.addEventListener("scroll", updateHeader, { passive: true });
  }

  /* ------------------------------------------------------------------
     Menú móvil
     ------------------------------------------------------------------ */
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("nav");
  if (toggle && nav) {
    var setOpen = function (open) {
      nav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Cerrar menú" : "Abrir menú");
    };

    toggle.addEventListener("click", function () {
      setOpen(!nav.classList.contains("is-open"));
    });

    nav.addEventListener("click", function (event) {
      if (event.target.closest("a")) setOpen(false);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });

    var desktop = window.matchMedia("(min-width: 961px)");
    var onDesktopChange = function (event) {
      if (event.matches) setOpen(false);
    };
    if (typeof desktop.addEventListener === "function") {
      desktop.addEventListener("change", onDesktopChange);
    } else if (typeof desktop.addListener === "function") {
      desktop.addListener(onDesktopChange);
    }
  }

  /* ------------------------------------------------------------------
     Pestañas de la muestra interactiva (WAI-ARIA tabs)
     ------------------------------------------------------------------ */
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]'));
  if (tabs.length) {
    var selectTab = function (tab, moveFocus) {
      tabs.forEach(function (item) {
        var selected = item === tab;
        item.setAttribute("aria-selected", String(selected));
        item.tabIndex = selected ? 0 : -1;
        var panel = document.getElementById(item.getAttribute("aria-controls"));
        if (panel) panel.hidden = !selected;
      });
      if (moveFocus) tab.focus();
    };

    tabs.forEach(function (tab, index) {
      tab.addEventListener("click", function () {
        selectTab(tab, false);
      });

      tab.addEventListener("keydown", function (event) {
        var next = null;
        if (event.key === "ArrowRight" || event.key === "ArrowDown") {
          next = tabs[(index + 1) % tabs.length];
        } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
          next = tabs[(index - 1 + tabs.length) % tabs.length];
        } else if (event.key === "Home") {
          next = tabs[0];
        } else if (event.key === "End") {
          next = tabs[tabs.length - 1];
        }
        if (next) {
          event.preventDefault();
          selectTab(next, true);
        }
      });
    });

    var initialTab = tabs.filter(function (tab) {
      return tab.getAttribute("aria-selected") === "true";
    })[0] || tabs[0];
    selectTab(initialTab, false);
  }
})();
