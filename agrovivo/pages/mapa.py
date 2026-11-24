"""Dibujar una parcela sobre el mapa (parte C/D): clic en cada esquina y la figura se forma sola."""
import json
import math
import secrets

import reflex as rx
from sqlmodel import Session, select

from ..components.layout import AjustesState, pagina
from ..db import TIPOS, engine
from ..models import Parcel, ParcelShape, Sensor

JS = """
(function () {
  if (window.agroListo) return; window.agroListo = true;
  window.__pts = []; var cola = [];
  function area(p) {
    if (p.length < 3) return 0; var k = Math.PI / 180, r = 6371000, la0 = p[0][0] * k, s = 0;
    var xy = p.map(function (q) { return [q[1] * k * r * Math.cos(la0), q[0] * k * r]; });
    for (var i = 0; i < xy.length; i++) { var a = xy[i], b = xy[(i + 1) % xy.length]; s += a[0] * b[1] - b[0] * a[1]; }
    return Math.abs(s / 2);
  }
  function iniciar() {
    var el = document.getElementById('mapa-dibujo');
    if (!window.L || !el || el._leaflet_id) return false;
    var m = L.map(el).setView([36.743, -3.519], 16);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      {maxZoom: 19, attribution: 'Imágenes © Esri'}).addTo(m);
    var capa = L.layerGroup().addTo(m), guardadas = L.layerGroup().addTo(m);
    function pintar() {
      capa.clearLayers();
      if (window.__pts.length > 2) L.polygon(window.__pts, {color: '#22c55e', fillOpacity: .35}).addTo(capa);
      else if (window.__pts.length > 1) L.polyline(window.__pts, {color: '#22c55e'}).addTo(capa);
      window.__pts.forEach(function (q) { L.circleMarker(q, {radius: 5, color: '#fff', fillColor: '#22c55e', fillOpacity: 1}).addTo(capa); });
      var t = document.getElementById('mapa-info');
      if (t) t.textContent = window.__pts.length + ' puntos · ' + Math.round(area(window.__pts)).toLocaleString('es-ES') + ' m²';
    }
    m.on('click', function (e) { window.__pts.push([+e.latlng.lat.toFixed(6), +e.latlng.lng.toFixed(6)]); pintar(); });
    window.agroDeshacer = function () { window.__pts.pop(); pintar(); };
    window.agroLimpiar = function () { window.__pts = []; pintar(); };
    window.agroFormas = function (fs) {
      guardadas.clearLayers();
      fs.forEach(function (f) { L.polygon(f.pts, {color: '#f59e0b', fillOpacity: .2}).bindTooltip(f.name, {permanent: true, direction: 'center'}).addTo(guardadas); });
      if (fs.length) m.fitBounds(L.featureGroup(fs.map(function (f) { return L.polygon(f.pts); })).getBounds().pad(.3));
    };
    cola.forEach(function (f) { window.agroFormas(f); });
    return true;
  }
  window.agroFormasCola = function (fs) { if (window.agroFormas) window.agroFormas(fs); else cola.push(fs); };
  var t = setInterval(function () { if (iniciar()) clearInterval(t); }, 300);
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
            formas = [{"name": p.name, "pts": json.loads(f.points)} for f in s.exec(select(ParcelShape))
                      if (p := s.get(Parcel, f.parcel_id))]
        return [rx.call_script(JS), rx.call_script(f"setTimeout(function(){{window.agroFormasCola({json.dumps(formas)})}}, 800)")]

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
        rx.text("Haz clic en cada esquina de la finca: al marcar 3 puntos aparece la figura y se calcula la superficie.", size="2", color="var(--gray-11)"),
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
