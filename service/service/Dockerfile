FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends wget ca-certificates \
 && wget -O /tmp/gg.deb https://github.com/grft-dev/graftcode-gateway/releases/latest/download/gg_linux_amd64.deb \
 && dpkg -i /tmp/gg.deb && rm /tmp/gg.deb
WORKDIR /app
COPY studymate.py .
ENV STUDYMATE_DB=/data/study.db
RUN mkdir /data
EXPOSE 80 81
CMD ["gg", "--runtime", "python", "--modules", "/app/"]
