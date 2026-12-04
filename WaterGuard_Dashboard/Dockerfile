FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg

WORKDIR /srv/waterguard
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py streamlit_app.py ./
COPY .streamlit/config.toml .streamlit/config.toml
COPY assets/dashboard.css assets/dashboard.css
COPY waterguard/ waterguard/
COPY data/simulation/simulated_data.csv data/simulation/leak_events.csv data/simulation/
COPY results/classical/classical_predictions.csv results/classical/
COPY results/ml/ml_predictions.csv results/ml/ml_validation.csv results/ml/
COPY models/waterguard_ml.joblib models/

EXPOSE 8501
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8501"]
