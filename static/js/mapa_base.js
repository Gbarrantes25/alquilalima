/* ============================================================
   AlquilaLima · capa base compartida por todos los mapas
   ------------------------------------------------------------
   Proveedor por defecto: ESRI World Street Map (baldosas
   gratuitas, SIN registro ni API key, servidas desde la CDN
   global de ArcGIS Online). Si falla, cambia automáticamente
   a las imágenes satelitales de ESRI.

   Opcional — estilo callejero de CARTO: pide una llave gratuita
   (sin cuenta, 5 millones de baldosas/mes) en
   https://carto.com/basemaps/apikey y pégala en CARTO_API_KEY.
   Sin llave, CARTO sirve baldosas con la marca de agua
   "API KEY REQUIRED" (política vigente desde 2026), por eso
   NO se usa si la llave está vacía.

   Evitar también tile.openstreetmap.org en producción: sus
   servidores voluntarios bloquean con 403 muchas IPs.
   ============================================================ */
(function () {
  'use strict';

  // Pega aquí tu llave de CARTO si quieres ese estilo ('' = ESRI).
  const CARTO_API_KEY = '';

  function listaProveedores() {
    const proveedores = [];
    if (CARTO_API_KEY) {
      proveedores.push({
        url: 'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=' + CARTO_API_KEY,
        opciones: {
          maxZoom: 20,
          subdomains: 'abcd',
          attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
        },
      });
    }
    proveedores.push(
      {
        // Mapa callejero de ESRI: sin llave, sin registro.
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
        opciones: {
          maxNativeZoom: 19,
          maxZoom: 20,
          attribution: 'Baldosas &copy; <a href="https://www.esri.com/">Esri</a> y sus proveedores',
        },
      },
      {
        // Respaldo: satélite de ESRI (Maxar / Earthstar).
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        opciones: {
          maxNativeZoom: 19,
          maxZoom: 20,
          attribution: 'Imágenes &copy; <a href="https://www.esri.com/">Esri</a>, Maxar, Earthstar Geographics',
        },
      }
    );
    return proveedores;
  }

  window.AlquilaLima = window.AlquilaLima || {};

  /* Agrega la capa base al mapa. Si el proveedor activo acumula
     varias baldosas con error (caída o bloqueo), cambia solo al
     siguiente de la lista. */
  window.AlquilaLima.capaBase = function (mapa) {
    const proveedores = listaProveedores();

    function activar(posicion) {
      const proveedor = proveedores[posicion];
      const capa = L.tileLayer(proveedor.url, proveedor.opciones).addTo(mapa);
      let errores = 0;
      capa.on('tileerror', function () {
        errores += 1;
        if (errores >= 6 && posicion < proveedores.length - 1) {
          console.warn('Proveedor de baldosas con errores: cambio al respaldo.');
          mapa.removeLayer(capa);
          activar(posicion + 1);
        }
      });
      return capa;
    }

    return activar(0);
  };
})();
