import requests
import streamlit as st
from config import F1_API_URL

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Mozilla/5.0"})


@st.cache_data(ttl=3600)
def _f1_takvim_ham(yil):
    r = SESSION.get(f"{F1_API_URL}/{yil}.json", timeout=15)
    r.raise_for_status()
    return r.json()["MRData"]["RaceTable"]["Races"]


def f1_takvim_getir(yil):
    try:
        return _f1_takvim_ham(yil), None
    except Exception as ex:
        return [], f"F1 takvimi alınamadı: {ex}"


@st.cache_data(ttl=1800)
def _f1_yaris_sonucu_ham(yil, round_no):
    r = SESSION.get(f"{F1_API_URL}/{yil}/{round_no}/results.json", timeout=15)
    r.raise_for_status()
    races = r.json()["MRData"]["RaceTable"]["Races"]
    return races[0].get("Results", []) if races else []


def f1_yaris_sonucu_getir(yil, round_no):
    try:
        return _f1_yaris_sonucu_ham(yil, round_no), None
    except Exception as ex:
        return [], f"Yarış sonucu alınamadı: {ex}"


@st.cache_data(ttl=1800)
def _f1_siralama_sonucu_ham(yil, round_no):
    r = SESSION.get(f"{F1_API_URL}/{yil}/{round_no}/qualifying.json", timeout=15)
    r.raise_for_status()
    races = r.json()["MRData"]["RaceTable"]["Races"]
    return races[0].get("QualifyingResults", []) if races else []


def f1_siralama_sonucu_getir(yil, round_no):
    try:
        return _f1_siralama_sonucu_ham(yil, round_no), None
    except Exception as ex:
        return [], f"Sıralama turları alınamadı: {ex}"


@st.cache_data(ttl=3600)
def _f1_pilotlar_ham(yil):
    r = SESSION.get(f"{F1_API_URL}/{yil}/driverStandings.json", timeout=15)
    r.raise_for_status()
    lists = r.json()["MRData"]["StandingsTable"]["StandingsLists"]
    return lists[0].get("DriverStandings", []) if lists else []


def f1_pilotlar_siralamasi_getir(yil):
    try:
        return _f1_pilotlar_ham(yil), None
    except Exception as ex:
        return [], f"Pilotlar sıralaması alınamadı: {ex}"


@st.cache_data(ttl=3600)
def _f1_takimlar_ham(yil):
    r = SESSION.get(f"{F1_API_URL}/{yil}/constructorStandings.json", timeout=15)
    r.raise_for_status()
    lists = r.json()["MRData"]["StandingsTable"]["StandingsLists"]
    return lists[0].get("ConstructorStandings", []) if lists else []


def f1_takimlar_siralamasi_getir(yil):
    try:
        return _f1_takimlar_ham(yil), None
    except Exception as ex:
        return [], f"Takımlar sıralaması alınamadı: {ex}"
