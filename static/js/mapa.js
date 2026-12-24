/* ============================================================
   AlquilaLima · mapa de búsqueda (Leaflet + markercluster)
   Carga el GeoJSON del servidor con los filtros activos y pinta
   marcadores de precio; con zoom >= 15 los clusters desaparecen.
   ============================================================ */
(function () {
  'use strict';

  const contenedor = document.getElementById('mapa');
  if (!contenedor || typeof L === 'undefined') return;

  const urlGeoJSON = contenedor.dataset.geojsonUrl;
  const formulario = document.getElementById('form-filtros');

  const mapa = L.map('mapa', { zoomControl: true }).setView([-12.0464, -77.0428], 11);

  // Baldosas de CARTO: gratuitas, sin API key y permitidas en producción.
  // NO usar tile.openstreetmap.org directamente: sus servidores
  // voluntarios bloquean con 403 las IPs de nubes como Render
  // (ver https://osm.wiki/Blocked).
  L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
    maxZoom: 20,
    subdomains: 'abcd',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
  }).addTo(mapa);

  const grupo = L.markerClusterGroup({
    // A partir del zoom 15 se muestran los pines individuales.
    disableClusteringAtZoom: 15,
    maxClusterRadius: 55,
    spiderfyOnMaxZoom: true,
    showCoverageOnHover: false,
    // Burbujas de cluster con la identidad visual de la plataforma.
    iconCreateFunction: function (cluster) {
      const cantidad = cluster.getChildCount();
      const tamano = cantidad > 99 ? 48 : cantidad > 9 ? 42 : 38;
      return L.divIcon({
        html: '<div class="cluster-alquilalima" style="width:' + tamano +
              'px;height:' + tamano + 'px;"><span>' + cantidad + '</span></div>',
        className: '',
        iconSize: L.point(tamano, tamano),
      });
    },
  });
  mapa.addLayer(grupo);

  function formatearPrecio(propiedades) {
    const precio = propiedades.precio.toLocaleString('es-PE');
    return propiedades.operacion === 'venta'
      ? 'S/ ' + precio
      : 'S/ ' + precio + '/mes';
  }

  function crearIcono(propiedades) {
    const clase = propiedades.operacion === 'venta'
      ? 'marcador--venta' : 'marcador--alquiler';
    return L.divIcon({
      html: '<div class="marcador ' + clase + '">S/ ' +
            propiedades.precio.toLocaleString('es-PE') +
            (propiedades.operacion === 'venta' ? '' : '') + '</div>',
      className: 'marcador-precio',
      iconSize: null,
    });
  }

  function crearPopup(propiedades) {
    const ventana = document.createElement('div');
    ventana.className = 'popup-tarjeta';
    const precio = document.createElement('p');
    precio.className = 'popup-precio';
    precio.textContent = formatearPrecio(propiedades);
    const titulo = document.createElement('p');
    titulo.className = 'popup-titulo';
    titulo.textContent = propiedades.titulo;
    const meta = document.createElement('p');
    meta.className = 'popup-meta';
    meta.textContent = propiedades.distrito + ' · ' + propiedades.tipo +
                       ' · ' + propiedades.habitaciones + ' hab.';
    const enlace = document.createElement('a');
    enlace.href = propiedades.url;
    enlace.textContent = 'Ver detalle';
    enlace.className = 'btn btn--primario btn--compacto';
    enlace.style.display = 'inline-block';
    enlace.style.marginTop = '4px';
    ventana.append(precio, titulo, meta, enlace);
    return ventana;
  }

  function dibujarGeoJSON(datos) {
    grupo.clearLayers();
    const capa = L.geoJSON(datos, {
      pointToLayer: function (caracteristica, latlng) {
        const marcador = L.marker(latlng, {
          icon: crearIcono(caracteristica.properties),
        });
        marcador.bindPopup(crearPopup(caracteristica.properties), {
          closeButton: true, minWidth: 190,
        });
        return marcador;
      },
    });
    grupo.addLayer(capa);
  }

  function parametrosActivos() {
    const parametros = new URLSearchParams();
    if (formulario) {
      new FormData(formulario).forEach(function (valor, clave) {
        if (valor && String(valor).trim() !== '') {
          parametros.append(clave, String(valor).trim());
        }
      });
    }
    return parametros.toString();
  }

  function recargar() {
    const consulta = parametrosActivos();
    fetch(urlGeoJSON + (consulta ? '?' + consulta : ''))
      .then(function (respuesta) { return respuesta.json(); })
      .then(dibujarGeoJSON)
      .catch(function (error) {
        console.error('No se pudo cargar el mapa:', error);
      });
  }

  // Cuando HTMX refresca los resultados, el mapa se sincroniza
  // con los mismos filtros.
  document.body.addEventListener('htmx:afterRequest', function (evento) {
    const elemento = evento.detail && evento.detail.elt;
    if (elemento && elemento.id === 'form-filtros') recargar();
  });

  // Carga inicial.
  recargar();
})();
