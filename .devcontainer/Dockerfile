# Dev container for cosmac-color-life: ROM/emulator work plus KiCad PCB design.
# Ubuntu 24.04 so KiCad's Python module (pcbnew) matches the system python3.
FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ARG KICAD_PPA=kicad/kicad-10.0-releases

# KiCad from the official PPA: kicad-cli, the pcbnew Python module, and the
# symbol and footprint libraries. The 3D model package (several GB) is left out;
# install kicad-packages3d if you want 3D renders.
RUN apt-get update \
 && apt-get install -y --no-install-recommends software-properties-common gpg-agent \
 && add-apt-repository -y "ppa:${KICAD_PPA}" \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      kicad kicad-symbols kicad-footprints kicad-templates \
      python3 python3-pip python3-venv make curl unzip jq poppler-utils python3-dev \
 && rm -rf /var/lib/apt/lists/*
