"""Consulta regional para o painel, independente do clima da maquete."""

import json
from threading import Lock
from time import monotonic
from urllib.parse import urlencode
from urllib.request import urlopen


LOCAL = "Botucatu, SP"
URL = "https://api.open-meteo.com/v1/forecast?" + urlencode({
    "latitude": -22.885833,
    "longitude": -48.445000,
    "timezone": "America/Sao_Paulo",
    "forecast_days": 3,
    "current": "temperature_2m,relative_humidity_2m,precipitation",
    "daily": "temperature_2m_min,temperature_2m_max,precipitation_probability_max",
})


def interpretar_clima(dados):
    atual = dados["current"]
    dias = dados["daily"]
    previsao = [
        {"dia": dia, "min_c": minima, "max_c": maxima, "chuva_pct": chuva}
        for dia, minima, maxima, chuva in zip(
            dias["time"], dias["temperature_2m_min"], dias["temperature_2m_max"],
            dias["precipitation_probability_max"], strict=True,
        )
    ]
    return {
        "local": LOCAL, "fonte": "Open-Meteo · estimativa e previsão regional",
        "temperatura_c": atual["temperature_2m"],
        "umidade_ar_pct": atual["relative_humidity_2m"],
        "precipitacao_mm": atual["precipitation"],
        "horario": atual["time"],
        "previsao": previsao,
    }


class ClimaRegional:
    def __init__(self):
        self._lock = Lock()
        self._atualizar_em = 0
        self._ultimo = None
        self._estado = None

    def consultar(self):
        with self._lock:
            if self._estado is not None and monotonic() < self._atualizar_em:
                return self._estado
            try:
                with urlopen(URL, timeout=2.5) as resposta:
                    self._ultimo = interpretar_clima(json.load(resposta))
                self._estado = self._ultimo
                self._atualizar_em = monotonic() + 900
            except (OSError, ValueError, KeyError, TypeError):
                self._estado = {
                    "local": LOCAL, "fonte": "Previsão regional indisponível no momento",
                    "temperatura_c": None, "umidade_ar_pct": None,
                    "precipitacao_mm": None, "horario": None, "previsao": [],
                }
                if self._ultimo is not None:
                    self._estado = {
                        **self._ultimo,
                        "fonte": "Open-Meteo · última consulta disponível, atualização indisponível",
                    }
                self._atualizar_em = monotonic() + 60
            return self._estado
