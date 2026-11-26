FROM debian:bookworm
RUN apt-get update && apt-get install -y --no-install-recommends calculix-ccx gmsh python3-gmsh python3-numpy python3-scipy && rm -rf /var/lib/apt/lists/*
WORKDIR /work
