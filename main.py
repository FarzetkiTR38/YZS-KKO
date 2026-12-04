"""Muratpaşa'da tek araçlı günlük kargo turu için Streamlit uygulaması."""

from html import escape
import os

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from core.ant_algorithm import ACOParameters
from core.google_maps import MapsError, driving_matrix, resolve_stops, route_map_url
from core.matrix_utils import load_sample, route_rows
from core.route_plan import plan_route
from visual.plotting import convergence_chart, maps_marker, route_map


SAMPLE = "OpenStreetMap / OSRM örneği"
LIVE = "Google Maps API"

st.set_page_config(page_title="Muratpaşa kargo rotası", page_icon="📦", layout="wide")
load_dotenv()


@st.cache_data(show_spinner=False, max_entries=12)
def sample_plan(parameters):
    stops, distances, map_tour = load_sample()
    return stops, distances, map_tour, plan_route(distances, parameters, map_tour)


def google_api_key(name):
    key = os.getenv(name, "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get(name, "")).strip()
    except StreamlitSecretNotFoundError:
        return ""


def live_plan(parameters, key, browser_key):
    sample_stops, _, _ = load_sample()
    with requests.Session() as client:
        stops = resolve_stops(client, key, sample_stops)
        distances = driving_matrix(client, key, stops)
        plan = plan_route(distances, parameters)
        try:
            map_url, map_distance = route_map_url(client, key, browser_key, stops, plan.selected)
            map_error = None
        except MapsError as error:
            map_url, map_distance, map_error = None, None, str(error)
    return {
        "source": LIVE, "stops": stops, "distances": distances, "plan": plan,
        "map_url": map_url, "map_distance": map_distance, "map_error": map_error,
    }


def local_result(parameters):
    stops, distances, map_tour, plan = sample_plan(parameters)
    return {
        "source": SAMPLE, "stops": stops, "distances": distances, "plan": plan,
        "map_tour": map_tour, "map_distance": map_tour["distance_m"],
    }


def km(meters):
    return f"{meters / 1000:.3f}".replace(".", ",") + " km"


def render_route(result):
    stops = result["stops"]
    tour = result["plan"].selected
    if result["source"] == LIVE:
        if result["map_url"] is not None:
            url = escape(result["map_url"], quote=True)
            st.html(
                f'<img src="{url}" alt="Google Maps üzerinde Muratpaşa teslimat turu" '
                'style="display:block;width:100%;height:auto;border-radius:10px">'
            )
            st.caption("D depoyu gösterir. 1–9 ve A–K işaretleri ziyaret sırasına karşılık gelir.")
        else:
            st.warning(result["map_error"])
        st.caption("Rota ve konum verisi Google Maps tarafından sağlanır.")
    else:
        map_tour = result["map_tour"]
        if tuple(map_tour["order"]) == tour.order:
            trip = route_map(stops, tour.order, map_tour["geometry"])
            st.iframe(trip.get_root().render(), height=490, alt="Depo ve 20 teslimat durağı")
            st.caption("D depoyu gösterir. Adresi görmek için haritadaki işaretlerden birini seç.")
        else:
            st.info("Bu turun yol geometrisi yerel örnekte bulunmuyor.")
    if result["map_distance"] is not None and abs(result["map_distance"] - tour.meters) >= 1:
        st.caption(f"Çizilen yolun uzunluğu {km(result['map_distance'])}. Tur puanı matris etaplarının toplamıdır.")


defaults = ACOParameters()
if "route_result" not in st.session_state:
    st.session_state.route_result = local_result(defaults)

with st.sidebar:
    st.header("Rota ayarları")
    with st.form("route_settings", border=False):
        source = st.selectbox("Veri kaynağı", [SAMPLE, LIVE])
        ants = st.number_input("Karınca sayısı", min_value=1, max_value=100, value=defaults.ants)
        iterations = st.number_input("İterasyon sayısı", min_value=1, max_value=500, value=defaults.iterations)
        st.markdown("**Algoritma parametreleri**")
        alpha = st.slider("Feromon etkisi (α)", 0.0, 5.0, defaults.alpha, 0.1)
        beta = st.slider("Mesafe etkisi (β)", 0.0, 8.0, defaults.beta, 0.1)
        evaporation = st.slider("Buharlaşma oranı (ρ)", 0.05, 0.95, defaults.evaporation, 0.05)
        seed = st.number_input("Rastgelelik tohumu", min_value=0, max_value=2_147_483_647, value=defaults.seed)
        submitted = st.form_submit_button("Rotayı hesapla", type="primary", width="stretch")
    st.caption("Google Maps modu için yerel API anahtarı gerekir.")

st.markdown(
    """<style>
    .block-container {padding-top: 2.5rem; max-width: 1420px}
    [data-testid="stMetric"] {
        padding: 0.85rem 1rem; border: 1px solid #DCE9E6; border-radius: 12px; background: #FFFFFF;
    }
    [data-testid="stMetricValue"] {font-variant-numeric: tabular-nums}
    iframe {border-radius: 10px}
    </style>""",
    unsafe_allow_html=True,
)
st.title("Muratpaşa kargo rotası")
st.write("Bir araç, 20 mağaza ve depoya dönen günlük teslimat turu.")

if submitted:
    parameters = ACOParameters(ants, iterations, alpha, beta, evaporation, seed)
    try:
        with st.spinner("Rota hesaplanıyor…"):
            if source == LIVE:
                key = google_api_key("GOOGLE_MAPS_API_KEY")
                if not key:
                    raise MapsError("Google Maps için GOOGLE_MAPS_API_KEY tanımlanmalı. Kurulum README'de açıklanıyor.")
                browser_key = google_api_key("GOOGLE_MAPS_BROWSER_KEY")
                if not browser_key:
                    raise MapsError("Harita için GOOGLE_MAPS_BROWSER_KEY tanımlanmalı. Kurulum README'de açıklanıyor.")
                st.session_state.route_result = live_plan(parameters, key, browser_key)
            else:
                st.session_state.route_result = local_result(parameters)
    except (MapsError, ValueError) as error:
        st.error(f"{error} Aşağıda son başarılı hesaplama gösteriliyor.")

result = st.session_state.route_result
stops, distances, plan = result["stops"], result["distances"], result["plan"]
st.caption(f"Veri kaynağı · {result['source']}    |    Depo · {stops[0].name}")
if result["source"] == SAMPLE:
    st.caption("© OpenStreetMap katkıcıları · [Veri lisansı](https://www.openstreetmap.org/copyright)")

first, second, third = st.columns(3)
first.metric("Seçilen turun mesafesi", km(plan.selected.meters))
second.metric("ACO ile bulunan", km(plan.aco.best.meters))
third.metric("En yakın komşu", km(plan.aco.nearest.meters))

map_column, chart_column = st.columns([1.85, 1], gap="medium")
with map_column:
    st.subheader("Teslimat haritası")
    render_route(result)
with chart_column:
    st.subheader("ACO yakınsaması")
    st.altair_chart(convergence_chart(plan.aco.history), width="stretch")
    st.caption("Her iterasyonda o ana kadar bulunan en düşük ACO mesafesi.")
    st.markdown("**Sonuç doğrulaması**")
    if plan.exact is None:
        st.write("Çözücü süre sınırına ulaştı. Hesaplanan en kısa geçerli tur gösteriliyor.")
    else:
        gap = (plan.aco.best.meters / plan.exact.meters - 1) * 100
        gap_text = f"{gap:.2f}".replace(".", ",")
        st.write(f"Matris optimumu **{km(plan.exact.meters)}**. ACO farkı **%{gap_text}**.")
    saved = (1 - plan.selected.meters / plan.aco.nearest.meters) * 100
    saved_text = f"{saved:.2f}".replace(".", ",")
    st.caption(f"En yakın komşuya göre mesafe kazancı %{saved_text}.")

route_tab, stops_tab, matrix_tab = st.tabs(["Ziyaret sırası", "Mağazalar", "Mesafe matrisi"])
with route_tab:
    rows = route_rows(stops, distances, plan.selected)
    if result["source"] == LIVE:
        for row in rows:
            row["Harita"] = maps_marker(row["Sıra"]) if row["Sıra"] <= len(stops) - 1 else "D"
    st.dataframe(
        pd.DataFrame(rows), hide_index=True, width="stretch",
        column_config={
            "Etap (km)": st.column_config.NumberColumn(format="%.3f"),
            "Toplam (km)": st.column_config.NumberColumn(format="%.3f"),
        },
    )
with stops_tab:
    locations = pd.DataFrame([{
        "Kod": stop.code, "Mağaza / depo": stop.name, "Adres": stop.address,
        "Enlem": stop.latitude, "Boylam": stop.longitude,
    } for stop in stops])
    st.dataframe(locations, hide_index=True, width="stretch")
with matrix_tab:
    codes = [stop.code for stop in stops]
    st.caption("Satır çıkış, sütun varış noktasıdır. Mesafeler metre cinsindendir.")
    st.dataframe(pd.DataFrame(distances, index=codes, columns=codes), width="stretch")
