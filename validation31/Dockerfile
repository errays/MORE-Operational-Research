# Standalone validation bundle; candidate recipe, not built in the audit environment.
FROM python:3.13.5-slim
WORKDIR /opt/more-validation
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY tools tools
COPY fixtures fixtures
COPY evidence/historical_hashes.json evidence/historical_hashes.json
RUN python tools/replay.py --output evidence/serial && python tools/replay.py --workers 2 --output evidence/parallel && python tools/test_validation.py
CMD ["python","tools/compare_qp.py","--certificates","evidence/serial","--output","evidence/qp_comparison.json"]
