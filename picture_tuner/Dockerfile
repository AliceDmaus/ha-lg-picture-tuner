FROM python:3.13-slim
# To update: change the commit here, build the image (.github/workflows/build-image.yml), then raise "version" in config.yaml.
ARG COMMIT=2e47c63faace57d3445edbfbe2ab5452ec683ee3
WORKDIR /app
ADD https://github.com/Chekushkin/webos-picture-tuner/archive/${COMMIT}.tar.gz /tmp/src.tar.gz
COPY patch.py guide.json deutsch.js inputs.js room.js run.sh /
RUN tar xzf /tmp/src.tar.gz --strip-components=1 -C /app \
 && rm /tmp/src.tar.gz \
 && pip install --no-cache-dir bscpylgtv==0.5.5 sqlitedict==2.1.0 websockets==17.4 \
 && python /patch.py /app/tuner
ENV TUNER_DATA=/data PYTHONUNBUFFERED=1
CMD ["sh", "/run.sh"]
