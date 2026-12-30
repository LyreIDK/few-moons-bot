FROM python:3.12-slim

WORKDIR /app

COPY requerimientos.txt .
RUN pip install --no-cache-dir -r requerimientos.txt

COPY . .

RUN useradd --create-home botuser
USER botuser
ENV PYTHONUNBUFFERED=1
CMD ["python", "main.py"]