FROM python:3.13-slim
WORKDIR /app
COPY app/requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt
COPY run.sh mark_keys.py /
COPY app /app
ENV TUNER_DATA=/data PYTHONUNBUFFERED=1
CMD ["sh", "/run.sh"]
