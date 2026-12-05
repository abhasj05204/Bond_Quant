FROM python:3.12.12-slim
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY src/ src/
COPY data/samples/ data/samples/
COPY data/calendars/ data/calendars/
COPY data/market/ data/market/
RUN useradd --system --uid 10001 bondquant
USER bondquant
ENTRYPOINT ["python", "-m", "bondquant"]
CMD ["price", "--input", "data/samples/fixed_rate.json"]
