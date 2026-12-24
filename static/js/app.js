/* ============================================================
   AlquilaLima · utilidades globales (HTMX + Alpine)
   ============================================================ */
(function () {
  'use strict';

  // Evita el doble clic en formularios POST (pagos, verificaciones).
  document.addEventListener('submit', function (evento) {
    const formulario = evento.target;
    if (formulario.method && formulario.method.toLowerCase() === 'post') {
      setTimeout(function () {
        const botones = formulario.querySelectorAll('button[type="submit"]');
        botones.forEach(function (boton) { boton.disabled = true; });
      }, 0);
    }
  });

  // Configuración menor de HTMX: indicador global mientras carga.
  document.addEventListener('DOMContentLoaded', function () {
    if (window.htmx) {
      window.htmx.config.includeIndicatorStyles = true;
    }
  });
})();
