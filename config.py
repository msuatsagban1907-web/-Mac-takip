import json
import os
from datetime import timedelta, timezone

FAVORI_DOSYASI = "favoriler.json"
ESPN_BASE = "https://site.api.espn.com/apis"
ESPN_SEARCH_URL = "https://site.web.api.espn.com/apis/search/v2"
F1_API_URL = "https://api.jolpi.ca/ergast/f1"

LIGLER = {
    "Süper Lig": "tur.1",
    "Premier Lig": "eng.1",
    "La Liga": "esp.1",
    "Serie A": "ita.1",
    "Şampiyonlar Ligi": "uefa.champions",
    "Avrupa Ligi": "uefa.europa",
}
TR_TZ = timezone(timedelta(hours=3))


def favorileri_yukle():
    if os.path.exists(FAVORI_DOSYASI):
        try:
            with open(FAVORI_DOSYASI, "r", encoding="utf-8") as f:
                veri = json.load(f)
                if isinstance(veri, dict):
                    return {
                        "futbol": list(veri.get("futbol", [])),
                        "f1": list(veri.get("f1", [])),
                    }
        except Exception:
            pass
    return {"futbol": [], "f1": []}


def favorileri_kaydet(favoriler):
    try:
        with open(FAVORI_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(favoriler, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
