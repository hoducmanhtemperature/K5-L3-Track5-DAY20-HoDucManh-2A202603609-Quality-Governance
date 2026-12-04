# Môi trường lab Ngày 20 đóng gói sẵn: Python 3.12, uv 0.13.10, gói theo uv.lock (kèm extra gx và obs),
# OPA 1.23.0 cho S3 và datacontract-cli 1.2.12 đã tải sẵn cho S2. Code của học viên không nằm trong image:
# compose gắn thư mục repo vào /lab, nên sửa ở máy là container thấy ngay.
#   docker compose build lab
#   docker compose run --rm lab python run.py all
FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f AS uv

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

ARG TARGETARCH
ARG OPA_VERSION=1.23.0
# SHA-256 lấy từ tệp .sha256 của bản phát hành OPA 1.23.0, đối chiếu ngày 03/12/2026.
ARG OPA_SHA256_amd64=5a3fe2aee94c370a5cdf59acca2101e2a48ae17d2cf911d45f0af6cdd3fe4e6a
ARG OPA_SHA256_arm64=488a597d39a09eb2909663f75d6ab918bcf38cd31a67c4475eb73313938fbd6b

COPY --from=uv /uv /uvx /usr/local/bin/

RUN set -eu; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl; \
    rm -rf /var/lib/apt/lists/*; \
    case "$TARGETARCH" in amd64) sum="$OPA_SHA256_amd64" ;; arm64) sum="$OPA_SHA256_arm64" ;; \
        *) echo "Không hỗ trợ kiến trúc $TARGETARCH" >&2; exit 1 ;; esac; \
    curl -fsSL -o /usr/local/bin/opa \
        "https://github.com/open-policy-agent/opa/releases/download/v${OPA_VERSION}/opa_linux_${TARGETARCH}_static"; \
    echo "$sum  /usr/local/bin/opa" | sha256sum -c -; \
    chmod 0755 /usr/local/bin/opa

# Venv nằm ngoài /lab để bind mount không che mất nó. Cache uv giữ bản datacontract-cli đã tải,
# nên S2 chạy được cả khi không có mạng. Mọi uid đều đọc và ghi được, vì compose chạy theo uid của máy.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    VIRTUAL_ENV=/opt/venv \
    UV_CACHE_DIR=/opt/uv-cache \
    UV_TOOL_DIR=/opt/uv-tools \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3.12 \
    UV_LINK_MODE=copy \
    PATH=/opt/venv/bin:$PATH \
    HOME=/tmp \
    PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LLM_MODE=mock \
    LAB_OPA_BIN=/usr/local/bin/opa

WORKDIR /opt/build
COPY pyproject.toml uv.lock .python-version ./
RUN set -eu; \
    uv sync --locked --extra gx --extra obs; \
    uv tool run --from 'datacontract-cli[duckdb]==1.2.12' datacontract --version; \
    opa version | head -1; \
    chmod -R a+rwX /opt/uv-cache /opt/uv-tools; \
    rm -rf /opt/build

WORKDIR /lab
CMD ["python", "check_setup.py"]
