from datetime import datetime, timezone
import requests
import streamlit as st
from config import F1_API_URL, TR_TZ


def utc_to_tr(tarih_str, saat_str):
    if not tarih_str:
        return None, ""
    if not saat_str:
        return datetime.strptime(tarih_str, "%Y-%m-%d").date(), "Saat belirsiz"
    dt_utc = datetime.strptime(f"{tarih_str} {saat_str.replace('Z', '')}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    dt_tr = dt_utc.astimezone(TR_TZ)
    return dt_tr.date(), dt_tr.strftime("%H:%M")


@st.cache_data(ttl=3600)
def f1_takvim_getir(yil):
    try:
        r = requests.get(f"{F1_API_URL}/{yil}.json", timeout=15)
        return r.json()["MRData"]["RaceTable"]["Races"]
    except Exception:
        return []


@st.cache_data(ttl=600)
def f1_yaris_sonucu_getir(yil, round_no):
    try:
        r = requests.get(f"{F1_API_URL}/{yil}/{round_no}/results.json", timeout=15)
        races = r.json()["MRData"]["RaceTable"]["Races"]
        return races[0]["Results"] if races else []
    except Exception:
        return []


@st.cache_data(ttl=600)
def f1_siralama_sonucu_getir(yil, round_no):
    try:
        r = requests.get(f"{F1_API_URL}/{yil}/{round_no}/qualifying.json", timeout=15)
        races = r.json()["MRData"]["RaceTable"]["Races"]
        return races[0]["QualifyingResults"] if races else []
    except Exception:
        return []


@st.cache_data(ttl=3600)
def f1_puan_durumu_getir(yil):
    try:
        d_r = requests.get(f"{F1_API_URL}/{yil}/driverStandings.json", timeout=15).json()
        c_r = requests.get(f"{F1_API_URL}/{yil}/constructorStandings.json", timeout=15).json()
        d_list = d_r["MRData"]["StandingsTable"]["StandingsLists"]
        c_list = c_r["MRData"]["StandingsTable"]["StandingsLists"]
        return (d_list[0]["DriverStandings"] if d_list else []), (c_list[0]["ConstructorStandings"] if c_list else [])
    except Exception:
        return [], []
