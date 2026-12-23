# ncaudit: tek komutla kurulum (CPU, GPU gerekmez).
#   Derleme : docker build -t ncaudit .
#   Testler : docker run --rm ncaudit
#   Kullanım: docker run --rm -v "${PWD}/data:/app/data" -v "${PWD}/results:/app/results" ncaudit ncaudit deney configs/experiments/<deney>.yaml
#   Örnek   : docker run --rm ncaudit sh -c "ncaudit denetle examples/ornek_veri.yaml && ncaudit deney examples/ornek_deney.yaml --out /tmp/sonuc && ncaudit rapor /tmp/sonuc/ornek_deney"
# Ham veri imaja girmez (lisans ve boyut); data/ klasörü çalıştırırken bağlanır.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# libgomp: XGBoost ve torch'un OpenMP bağımlılığı
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

COPY requirements-lock.txt ./
RUN python -m pip install -r requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cpu

COPY pyproject.toml README.md LICENSE NOTICE ./
COPY src ./src
RUN python -m pip install --no-deps -e .

COPY configs ./configs
COPY tests ./tests
COPY examples ./examples

RUN useradd --create-home ncaudit && mkdir -p data/raw data/processed results && chown -R ncaudit /app
USER ncaudit

CMD ["python", "-m", "pytest", "-q", "-rs"]
