FROM --platform=$BUILDPLATFORM golang:1.20 AS web
COPY web /src
WORKDIR /src
RUN CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -o /nodesweb .

FROM --platform=linux/amd64 debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    openssh-client ca-certificates xvfb x11vnc novnc websockify openbox dbus-x11 \
    libxcb1 libxcb-xkb1 libxkbcommon0 libxkbcommon-x11-0 libx11-6 libx11-xcb1 libwayland-client0 \
    libfontconfig1 libfreetype6 libvulkan1 mesa-vulkan-drivers libgl1-mesa-dri libegl1 libssl3 \
    fonts-dejavu-core procps jq \
 && rm -rf /var/lib/apt/lists/*
COPY vendor/core/herdr-core /usr/local/bin/herdr-core
RUN ln -s herdr-core /usr/local/bin/hc
COPY vendor/app/herdr-app/ /opt/herdr-app/
RUN ln -s /opt/herdr-app/herdr-app /usr/local/bin/herdr-app
COPY --from=web /nodesweb /usr/local/bin/nodesweb
COPY docker/user/entrypoint.sh /entrypoint.sh
# Short home on purpose: hc's socket path limit is about 100 bytes (ADR 0004).
ENV HOME=/h USER=person DISPLAY=:1 XDG_RUNTIME_DIR=/tmp/xdg QEMU_CPU=qemu64,+sse4.2,+popcnt,+ssse3,+cx16 LP_NATIVE_VECTOR_WIDTH=128
ENTRYPOINT ["/entrypoint.sh"]
