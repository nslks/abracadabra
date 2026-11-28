# abracadabra – CAD toolchain for agent-driven 3D printing.
# Everything (Python, OpenCASCADE, renderer) lives in this image; the host only needs Docker.
FROM python:3.13-slim-bookworm

ENV LANG=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib \
    XDG_CACHE_HOME=/tmp/cache \
    ABRA_IN_CONTAINER=1 \
    PYTHONPATH=/work

# Runtime libs for OpenCASCADE + fonts for text on models.
# The fontconfig sample config is removed because OCP's bundled fontconfig warns about it.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      libgl1 libglu1-mesa libx11-6 libxext6 libxrender1 libfontconfig1 \
      fonts-dejavu-core git \
 && rm -rf /var/lib/apt/lists/* \
 && rm -f /usr/share/fontconfig/conf.avail/05-reset-dirs-sample.conf

COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

# Bake the tool into the image so it also works without the repo mounted.
# When the repo is mounted at /work, PYTHONPATH makes the mounted copy win.
COPY pyproject.toml README.md /opt/abracadabra/
COPY abracadabra /opt/abracadabra/abracadabra
RUN pip install --no-deps /opt/abracadabra

WORKDIR /work
CMD ["python", "-m", "abracadabra", "--help"]
