# Харнес для проверки навыка (B-8.2): opencode 1.19.4 (open source) + зависимости навыка.
# В контейнер монтируются только навык, каталог, веса моделей и рабочий каталог прогона:
# у агента нет доступа к домашнему каталогу оператора и закрытым данным.
FROM python:3.12-slim

ARG OPENCODE_VERSION=1.19.4
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates unzip git \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://opencode.ai/install | bash -s -- --version "${OPENCODE_VERSION}" --no-modify-path \
 && ln -s /root/.opencode/bin/opencode /usr/local/bin/opencode \
 && opencode --version

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /work
