/* NovaPay UI behaviour: theme, navigation, table search, confirmations, charts. */

(function () {
  var THEME_KEY = 'novapay-theme';
  var root = document.documentElement;
  var chartRegistry = [];

  function currentTheme() {
    return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }

  function syncThemeButtons(theme) {
    var label = theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
      button.setAttribute('aria-label', label);
      button.setAttribute('title', label);
      button.setAttribute('aria-pressed', String(theme === 'dark'));
    });
  }

  function setTheme(theme, persist) {
    var next = theme === 'dark' ? 'dark' : 'light';
    root.setAttribute('data-theme', next);
    if (persist) {
      try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* storage may be blocked */ }
    }
    syncThemeButtons(next);
    window.dispatchEvent(new CustomEvent('novapay-theme-change', { detail: { theme: next } }));
  }

  window.setTheme = setTheme;

  /* Read a chart colour from the active CSS variables. */
  window.chartColor = function (name) {
    var value = getComputedStyle(document.documentElement).getPropertyValue('--chart-' + name);
    return value ? value.trim() : '#3457d5';
  };

  function chartOptions(config) {
    var templateOptions = config.options || {};
    var templatePlugins = templateOptions.plugins || {};
    var templateLegend = templatePlugins.legend || {};
    var templateLabels = templateLegend.labels || {};
    var templateScales = templateOptions.scales || {};
    var isPie = config.type === 'doughnut' || config.type === 'pie';

    var options = Object.assign({}, templateOptions, {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 250 },
      plugins: Object.assign({}, templatePlugins, {
        legend: Object.assign({}, templateLegend, {
          labels: Object.assign({
            boxWidth: 12,
            boxHeight: 12,
            font: { size: 11 },
            color: window.chartColor('text')
          }, templateLabels)
        })
      })
    });

    if (!isPie) {
      options.scales = {
        y: Object.assign({
          beginAtZero: true,
          grid: { color: window.chartColor('grid') },
          ticks: { color: window.chartColor('text'), font: { size: 11 } }
        }, templateScales.y || {}),
        x: Object.assign({
          grid: { display: false, color: window.chartColor('grid') },
          ticks: { color: window.chartColor('text'), font: { size: 11 } }
        }, templateScales.x || {})
      };
    }

    return options;
  }

  /* Rebuild charts when the theme changes so labels and grids follow the palette. */
  function redrawCharts() {
    if (typeof Chart === 'undefined') return;
    chartRegistry.forEach(function (entry) {
      var canvas = document.getElementById(entry.canvasId);
      if (!canvas) return;
      var existing = Chart.getChart(canvas);
      if (existing) existing.destroy();
      new Chart(canvas, Object.assign({}, entry.config, { options: chartOptions(entry.config) }));
    });
  }

  window.addEventListener('novapay-theme-change', redrawCharts);

  window.makeChart = function (canvasId, config) {
    var canvas = document.getElementById(canvasId);
    if (!canvas || typeof Chart === 'undefined') return null;

    var index = chartRegistry.findIndex(function (item) { return item.canvasId === canvasId; });
    if (index !== -1) chartRegistry.splice(index, 1);
    chartRegistry.push({ canvasId: canvasId, config: config });

    return new Chart(canvas, Object.assign({}, config, { options: chartOptions(config) }));
  };

  document.addEventListener('DOMContentLoaded', function () {
    syncThemeButtons(currentTheme());

    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
      button.addEventListener('click', function () {
        setTheme(currentTheme() === 'dark' ? 'light' : 'dark', true);
      });
    });

    /* Mobile navigation: off-canvas sidebar with a backdrop. */
    var toggle = document.getElementById('menuToggle');
    var sidebar = document.getElementById('sidebar');
    var backdrop = document.getElementById('sidebarBackdrop');
    if (toggle && sidebar) {
      function setNav(open) {
        sidebar.classList.toggle('open', open);
        document.body.classList.toggle('sidebar-open', open);
        toggle.setAttribute('aria-expanded', String(open));
      }
      toggle.addEventListener('click', function () {
        setNav(!sidebar.classList.contains('open'));
      });
      if (backdrop) backdrop.addEventListener('click', function () { setNav(false); });
      sidebar.querySelectorAll('.nav-item').forEach(function (link) {
        link.addEventListener('click', function () { setNav(false); });
      });
      document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') setNav(false);
      });
    }

    /* Client-side filter for the current page of a table. */
    document.querySelectorAll('[data-table-search]').forEach(function (input) {
      input.addEventListener('input', function () {
        var table = document.querySelector(input.dataset.tableSearch);
        if (!table) return;
        var term = input.value.trim().toLowerCase();
        table.querySelectorAll('tbody tr').forEach(function (row) {
          row.style.display = row.textContent.toLowerCase().includes(term) ? '' : 'none';
        });
      });
    });

    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
      });
    });
  });

  window.printSlip = function () { window.print(); };
})();
