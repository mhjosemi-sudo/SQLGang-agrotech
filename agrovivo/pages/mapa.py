"""Dibujar una parcela sobre el mapa (parte C/D): clic en cada esquina y la figura se forma sola."""
import json
import math
import secrets

import reflex as rx
from sqlmodel import Session, select

from ..components.estilo import COLORES, COLORES_MAPA
from ..components.layout import AjustesState, pagina
from ..db import TIPOS, engine
from ..models import Parcel, ParcelShape, Sensor
from ..services.cultivos import umbral
from ..state.datos import resumen_parcelas

JS = """
(function () {
  window.agroFormas = null;  // se vuelve a crear con el mapa nuevo
  function area(p) {
    if (p.length < 3) return 0; var k = Math.PI / 180, r = 6371000, la0 = p[0][0] * k, s = 0;
    var xy = p.map(function (q) { return [q[1] * k * r * Math.cos(la0), q[0] * k * r]; });
    for (var i = 0; i < xy.length; i++) { var a = xy[i], b = xy[(i + 1) % xy.length]; s += a[0] * b[1] - b[0] * a[1]; }
    return Math.abs(s / 2);
  }
  function iniciar() {
    var el = document.getElementById('mapa-dibujo');
    if (!window.L || !el || el._leaflet_id) return false;
    window.__pts = []; var rect = false, esq = null;
    var m = L.map(el, {doubleClickZoom: false}).setView([36.743, -3.519], 16);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      {maxZoom: 19, attribution: 'Imágenes © Esri'}).addTo(m);
    var forma = L.layerGroup().addTo(m), marcas = L.layerGroup().addTo(m), guardadas = L.layerGroup().addTo(m);
    function info() {
      var t = document.getElementById('mapa-info');
      if (t) t.textContent = window.__pts.length + ' puntos · ' + Math.round(area(window.__pts)).toLocaleString('es-ES') + ' m²';
    }
    function pintarForma() {
      forma.clearLayers();
      if (window.__pts.length > 2) L.polygon(window.__pts, {color: '__AZUL__', fillOpacity: .35}).addTo(forma);
      else if (window.__pts.length > 1) L.polyline(window.__pts, {color: '__AZUL__'}).addTo(forma);
      info();
    }
    function pintar() {  // puntos arrastrables; clic derecho o doble clic sobre un punto lo borra
      marcas.clearLayers(); pintarForma();
      window.__pts.forEach(function (q, i) {
        var mk = L.marker(q, {draggable: true, icon: L.divIcon({className: '', iconSize: [16, 16], iconAnchor: [8, 8],
          html: '<div style="width:16px;height:16px;border-radius:50%;background:__AZUL__;border:2px solid __PAPEL__;box-shadow:0 0 3px __TINTA__"></div>'})}).addTo(marcas);
        mk.on('drag', function (e) { window.__pts[i] = [+e.latlng.lat.toFixed(6), +e.latlng.lng.toFixed(6)]; pintarForma(); });
        var borrar = function () { window.__pts.splice(i, 1); pintar(); };
        mk.on('contextmenu', borrar); mk.on('dblclick', borrar);
      });
    }
    m.on('click', function (e) {
      var p = [+e.latlng.lat.toFixed(6), +e.latlng.lng.toFixed(6)];
      if (rect) {  // modo rectángulo: dos esquinas opuestas
        if (!esq) { esq = p; window.__pts = [p]; pintar(); return; }
        window.__pts = [esq, [esq[0], p[1]], p, [p[0], esq[1]]]; esq = null; rect = false; ponerModo(); pintar(); return;
      }
      window.__pts.push(p); pintar();
    });
    function ponerModo() { var b = document.getElementById('mapa-rect'); if (b) b.textContent = rect ? 'Rectángulo: 2 clics…' : 'Rectángulo'; }
    window.agroRect = function () { rect = !rect; esq = null; if (rect) { window.__pts = []; pintar(); } ponerModo(); };
    window.agroDeshacer = function () { window.__pts.pop(); pintar(); };
    window.agroLimpiar = function () { window.__pts = []; esq = null; pintar(); };
    window.agroBuscar = function () {
      var q = (document.getElementById('mapa-buscar') || {}).value; if (!q) return;
      fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + encodeURIComponent(q))
        .then(function (r) { return r.json(); })
        .then(function (j) { if (j.length) m.setView([+j[0].lat, +j[0].lon], 17); });
    };
    window.agroFormas = function (fs) {
      guardadas.clearLayers();
      fs.forEach(function (f) { L.polygon(f.pts, {color: f.color, fillColor: f.color, weight: 2, fillOpacity: .35, interactive: false}).bindTooltip(f.name, {permanent: true, direction: 'center'}).addTo(guardadas); });
      if (fs.length) m.fitBounds(L.featureGroup(fs.map(function (f) { return L.polygon(f.pts); })).getBounds().pad(.3));
    };
    pintar();
    if (window.__formas) window.agroFormas(window.__formas);
    return true;
  }
  window.agroFormasCola = function (fs) { window.__formas = fs; if (window.agroFormas) window.agroFormas(fs); };
  var t = setInterval(function () { if (iniciar()) clearInterval(t); }, 300);
  setTimeout(function () { clearInterval(t); }, 20000);
})();
"""


def _area_centro(pts: list[list[float]]) -> tuple[float, float, float]:
    la0 = math.radians(pts[0][0])
    xy = [(math.radians(lon) * 6371000 * math.cos(la0), math.radians(lat) * 6371000) for lat, lon in pts]
    a = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]))) / 2
    return a, sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


class MapaState(rx.State):
    nombre: str = ""
    cultivo: str = ""

    @rx.event
    def set_nombre(self, v: str):
        self.nombre = v

    @rx.event
    def set_cultivo(self, v: str):
        self.cultivo = v

    @rx.event
    def cargar(self):
        with Session(engine) as s:
            estados = {f["id"]: f for f in resumen_parcelas()}
            formas = []
            for f in s.exec(select(ParcelShape)):
                p = s.get(Parcel, f.parcel_id)
                if not p:
                    continue
                suelo = next((x for x in estados.get(p.id, {"sensores": []})["sensores"] if x["tipo"] == "soil_moisture"), None)
                formas.append({"name": f"{p.name} · suelo {suelo['valor']}" if suelo else p.name, "pts": json.loads(f.points),
                               "color": COLORES_MAPA[suelo["estado"] if suelo else "sin_datos"]})
        return [rx.call_script(JS.replace("__AZUL__", COLORES["azul"]).replace("__PAPEL__", COLORES["papel"]).replace("__TINTA__", COLORES["tinta"])), rx.call_script(f"setTimeout(function(){{window.agroFormasCola({json.dumps(formas)})}}, 800)")]

    @rx.event
    def pedir_puntos(self):
        if not self.nombre.strip():
            return rx.toast.error("Ponle un nombre a la parcela")
        return rx.call_script("JSON.stringify(window.__pts || [])", callback=MapaState.guardar)

    @rx.event
    def guardar(self, puntos: str):
        try:
            pts = [[float(a), float(b)] for a, b in json.loads(puntos)]
        except (ValueError, TypeError):
            return rx.toast.error("Dibujo no válido")
        if len(pts) < 3:
            return rx.toast.error("Marca al menos 3 puntos en el mapa")
        area, lat, lon = _area_centro(pts)
        with Session(engine) as s:
            p = Parcel(name=self.nombre.strip(), crop=self.cultivo.strip(), lat=lat, lon=lon, area_m2=round(area))
            s.add(p)
            s.flush()
            s.add(ParcelShape(parcel_id=p.id, points=json.dumps(pts)))
            for tipo, (unidad, mn, mx) in TIPOS.items():
                mn, mx = umbral(self.cultivo, tipo, (mn, mx))
                s.add(Sensor(parcel_id=p.id, type=tipo, unit=unidad, min_value=mn, max_value=mx, api_key=secrets.token_urlsafe(12)))
            s.commit()
        self.nombre, self.cultivo = "", ""
        return [AjustesState.cargar, rx.call_script("window.agroLimpiar()"), MapaState.cargar,
                rx.toast.success(f"Parcela guardada ({area:,.0f} m²)".replace(",", "."))]


@rx.page(route="/mapa", title="Agrovivo | Dibujar parcela", on_load=MapaState.cargar)
def mapa() -> rx.Component:
    return pagina(
        rx.el.link(rel="stylesheet", href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"),
        rx.script(src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"),
        rx.heading("Dibujar parcela", size="6", margin_bottom="0.3em"),
        rx.text("Clic en cada esquina: con 3 puntos aparece la figura y su superficie. Arrastra un punto para moverlo; clic derecho o doble clic sobre un punto lo borra.", size="2", color="var(--gray-11)"),
        rx.hstack(
            rx.el.input(id="mapa-buscar", placeholder="Buscar lugar (ej. Motril)", style={"flex": "1", "padding": "6px 10px", "borderRadius": "6px", "border": "1px solid var(--gray-6)", "background": "var(--gray-2)", "color": "var(--gray-12)"}),
            rx.button("Buscar", variant="soft", on_click=rx.call_script("window.agroBuscar && window.agroBuscar()")),
            rx.button("Rectángulo", id="mapa-rect", variant="soft", on_click=rx.call_script("window.agroRect && window.agroRect()")),
            width="100%", margin_top="0.6em"),
        rx.box(id="mapa-dibujo", height="55vh", min_height="320px", width="100%", margin_y="0.8em", border_radius="10px",
               border="1px solid var(--gray-6)", overflow="hidden"),
        rx.hstack(
            rx.text("0 puntos · 0 m²", id="mapa-info", weight="medium"),
            rx.spacer(),
            rx.button("Deshacer", variant="soft", on_click=rx.call_script("window.agroDeshacer && window.agroDeshacer()")),
            rx.button("Limpiar", variant="soft", color_scheme="red", on_click=rx.call_script("window.agroLimpiar && window.agroLimpiar()")),
            width="100%",
        ),
        rx.hstack(
            rx.input(placeholder="Nombre de la parcela", value=MapaState.nombre, on_change=MapaState.set_nombre, flex="1"),
            rx.input(placeholder="Cultivo (ej. Aguacate)", value=MapaState.cultivo, on_change=MapaState.set_cultivo, flex="1"),
            rx.button("Guardar parcela", on_click=MapaState.pedir_puntos),
            margin_top="0.8em", width="100%", wrap="wrap",
        ),
    )
