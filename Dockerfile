# Obraz z mini-API paczkomatów InPost (FastAPI + uvicorn).
# Budowanie:   docker build -t paczkomaty-api .
# Uruchomienie: docker run -p 8000:8000 paczkomaty-api
FROM python:3.13-slim

# Bez plików .pyc i z logami wypisywanymi od razu (widać je w `docker logs`).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Najpierw same zależności: ta warstwa jest budowana ponownie tylko wtedy,
# gdy zmieni się requirements.txt, więc kolejne budowania są szybkie.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Kod API, baza danych i testy (testy porównują wyniki z statystyki_osiedla.csv).
COPY pyproject.toml paczkomaty.sqlite statystyki_osiedla.csv ./
COPY src/ src/
COPY tests/ tests/

# Serwer nie musi działać jako root (katalog /app należy do użytkownika api,
# żeby pytest mógł zapisać swoją pamięć podręczną).
RUN useradd --create-home api && chown -R api /app
USER api

EXPOSE 8000

# Docker co 30 s sprawdza endpoint /zdrowie (status "healthy" w `docker ps`).
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/zdrowie', timeout=4)"

CMD ["uvicorn", "paczkomaty_api.main:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
