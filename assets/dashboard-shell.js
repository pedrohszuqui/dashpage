/* Viveiro Ramires — Dashpage Shared Dashboard Shell
 * - Sincroniza modo claro/escuro com o portal (localStorage + meta color-scheme)
 * - Adapta cores de Chart.js (eixos, grades e legendas) ao tema ativo
 * - Exibe barra compacta de retorno + seletor de dashboards quando aberto fora de iframe
 * - Garante rolagem horizontal suave em tabelas no mobile
 */
(function () {
  "use strict";

  const schemeMeta = document.querySelector('meta[name="color-scheme"]');
  let themeColorMeta = document.querySelector('meta[name="theme-color"]');
  if (!themeColorMeta) {
    themeColorMeta = document.createElement("meta");
    themeColorMeta.name = "theme-color";
    document.head.appendChild(themeColorMeta);
  }
  const darkMedia = window.matchMedia("(prefers-color-scheme: dark)");

  function getStoredScheme() {
    try {
      const val = localStorage.getItem("color-scheme");
      return val === "light" || val === "dark" ? val : null;
    } catch (_) {
      return null;
    }
  }

  function getEffectiveScheme() {
    const metaVal = schemeMeta ? schemeMeta.content : "light dark";
    if (metaVal === "light" || metaVal === "dark") return metaVal;
    return darkMedia.matches ? "dark" : "light";
  }

  function remapDatasetColor(color, isDark) {
    if (typeof color !== "string") return color;
    const c = color.trim().toLowerCase();
    // Promove séries em tinta escura/azul profundo para bom contraste no modo escuro
    if (isDark) {
      if (c === "#14201b" || c === "#0a2416" || c === "#1e293b" || c === "#3a473f") return "#9AC4AC";
      if (c.startsWith("rgba(20,32,27") || c.startsWith("rgba(20, 32, 27")) return "rgba(176, 208, 190, 0.42)";
      if (c === "#1565c0") return "#5BA4F5";
      if (c === "#008f3d") return "#37A863";
      if (c === "#b9563f") return "#D47A63";
    }
    return color;
  }

  function applyChartTheme() {
    const isDark = getEffectiveScheme() === "dark";
    if (typeof window.Chart === "undefined") return;

    const tickColor = isDark ? "#9AB0A3" : "#5A6B63";
    const legendColor = isDark ? "#BED0C5" : "#3A473F";
    const gridColor = isDark ? "rgba(237, 244, 240, 0.09)" : "rgba(20, 32, 27, 0.07)";

    try {
      window.Chart.defaults.color = tickColor;
      window.Chart.defaults.borderColor = gridColor;

      const instances = window.Chart.instances
        ? Object.values(window.Chart.instances)
        : [];
      for (const chart of instances) {
        if (!chart || !chart.options) continue;
        const scales = chart.options.scales || {};
        for (const key of Object.keys(scales)) {
          const sc = scales[key];
          if (!sc) continue;
          if (sc.ticks) sc.ticks.color = tickColor;
          if (sc.title) sc.title.color = legendColor;
          if (sc.grid && sc.grid.display !== false) sc.grid.color = gridColor;
        }
        const plugins = chart.options.plugins || {};
        if (plugins.legend && plugins.legend.labels) {
          plugins.legend.labels.color = legendColor;
        }
        if (plugins.title) {
          plugins.title.color = isDark ? "#EDF4F0" : "#14201B";
        }
        if (chart.data && Array.isArray(chart.data.datasets)) {
          for (const ds of chart.data.datasets) {
            if (!ds) continue;
            if (!ds._dpOrigBg && ds.backgroundColor !== undefined) ds._dpOrigBg = ds.backgroundColor;
            if (!ds._dpOrigBorder && ds.borderColor !== undefined) ds._dpOrigBorder = ds.borderColor;
            if (isDark) {
              if (typeof ds._dpOrigBg === "string") ds.backgroundColor = remapDatasetColor(ds._dpOrigBg, true);
              if (typeof ds._dpOrigBorder === "string") ds.borderColor = remapDatasetColor(ds._dpOrigBorder, true);
            } else {
              if (ds._dpOrigBg !== undefined) ds.backgroundColor = ds._dpOrigBg;
              if (ds._dpOrigBorder !== undefined) ds.borderColor = ds._dpOrigBorder;
            }
          }
        }
        chart.update("none");
      }
    } catch (_) {}
  }

  function syncTheme() {
    const eff = getEffectiveScheme();
    themeColorMeta.content = eff === "dark" ? "#0B1711" : "#F5F7F6";
    const btn = document.getElementById("dpThemeBtn");
    if (btn) {
      btn.title = eff === "dark" ? "Ativar modo claro" : "Ativar modo escuro";
    }
    applyChartTheme();
  }

  function setSchemeOverride(val) {
    if (schemeMeta) {
      schemeMeta.content = val === "light" || val === "dark" ? val : "light dark";
    }
    syncTheme();
  }

  function toggleTheme() {
    const current = getEffectiveScheme();
    const target = current === "dark" ? "light" : "dark";
    const system = darkMedia.matches ? "dark" : "light";

    if (target === system) {
      try { localStorage.removeItem("color-scheme"); } catch (_) {}
      setSchemeOverride(null);
    } else {
      try { localStorage.setItem("color-scheme", target); } catch (_) {}
      setSchemeOverride(target);
    }
  }

  function mountShellBar() {
    // Não duplica barra quando o dashboard está dentro do visualizador rápido (iframe)
    if (window.self !== window.top) return;
    if (document.getElementById("dpShellBar")) return;

    const currentFile = decodeURIComponent(window.location.pathname.split("/").pop() || "");
    const dashboards = (window.DASHBOARDS_DATA && window.DASHBOARDS_DATA.dashboards) || [];

    const bar = document.createElement("nav");
    bar.id = "dpShellBar";
    bar.className = "dp-shell-bar";
    bar.setAttribute("aria-label", "Navegação da Central de Dashboards");

    const optionsHtml = dashboards
      .map((d) => {
        const selected = d.file === currentFile ? " selected" : "";
        const safeTitle = String(d.title)
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;");
        const safeFile = String(d.file).replace(/"/g, "&quot;");
        return `<option value="${safeFile}"${selected}>${safeTitle}</option>`;
      })
      .join("");

    bar.innerHTML = `
      <div class="dp-shell-inner">
        <a class="dp-back-btn" href="./">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="m15 18-6-6 6-6"/>
          </svg>
          <span>Central</span>
        </a>
        <div class="dp-switcher-wrap">
          ${dashboards.length ? `<select class="dp-switcher" id="dpSwitcher" aria-label="Trocar de dashboard">${optionsHtml}</select>` : ""}
        </div>
        <button type="button" class="dp-theme-btn" id="dpThemeBtn" title="Alternar tema claro/escuro">
          <span class="dp-opt-dark">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>
            </svg>
          </span>
          <span class="dp-opt-light">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="4"/>
              <path d="M12 2v2"/><path d="M12 20v2"/>
              <path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/>
              <path d="M2 12h2"/><path d="M20 12h2"/>
              <path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>
            </svg>
          </span>
        </button>
      </div>
    `;

    document.documentElement.classList.add("dp-has-shell");
    document.body.insertBefore(bar, document.body.firstChild);

    const switcher = document.getElementById("dpSwitcher");
    if (switcher) {
      switcher.addEventListener("change", () => {
        if (switcher.value && switcher.value !== currentFile) {
          window.location.href = switcher.value;
        }
      });
    }

    const themeBtn = document.getElementById("dpThemeBtn");
    if (themeBtn) {
      themeBtn.addEventListener("click", toggleTheme);
    }
  }

  function enhanceMobileTables() {
    document.querySelectorAll("table").forEach((tbl) => {
      const parent = tbl.parentElement;
      if (!parent) return;
      const style = window.getComputedStyle(parent);
      if (style.overflowX === "auto" || style.overflowX === "scroll") return;
      const wrap = document.createElement("div");
      wrap.className = "dp-table-scroll";
      wrap.setAttribute("tabindex", "0");
      parent.insertBefore(wrap, tbl);
      wrap.appendChild(tbl);
    });
  }

  // Ouve troca de tema vinda do portal (iframe postMessage ou outra aba storage)
  window.addEventListener("storage", (ev) => {
    if (ev.key === "color-scheme") {
      setSchemeOverride(getStoredScheme());
    }
  });

  window.addEventListener("message", (ev) => {
    if (ev.origin !== window.location.origin) return;
    if (ev.data && ev.data.type === "dashpage-theme") {
      setSchemeOverride(ev.data.scheme);
    }
  });

  darkMedia.addEventListener("change", syncTheme);

  // Aplica tema após carregamento inicial e após eventuais re-renders de gráficos
  function init() {
    mountShellBar();
    enhanceMobileTables();
    syncTheme();
    window.setTimeout(applyChartTheme, 250);
    window.setTimeout(applyChartTheme, 900);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
  window.addEventListener("load", applyChartTheme);
})();
