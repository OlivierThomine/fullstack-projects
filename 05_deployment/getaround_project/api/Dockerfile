FROM python:3.10-slim

WORKDIR /app

COPY . .

RUN python -m pip install --no-cache-dir -r requirements_api.txt

EXPOSE 7860

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "7860"]