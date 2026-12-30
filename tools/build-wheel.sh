#!/usr/bin/env bash
# Build from the canonical schema in a fresh staging directory.
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
output=${1:-"$PWD/dist"}
python=${PYTHON:-python3}
mkdir -p "$output"
output=$(cd -- "$output" && pwd)
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT

mkdir "$stage/ns3gym"
cp "$root/model/ns3gym/"{pyproject.toml,README.md,LICENSE} "$stage/"
cp "$root/model/ns3gym/ns3gym/"{__init__.py,ns3env.py,start_sim.py} "$stage/ns3gym/"
proto_include=$("$python" -c 'from pathlib import Path; import grpc_tools; print(Path(grpc_tools.__file__).parent / "_proto")')
"$python" -m grpc_tools.protoc -I "$root/model" -I "$proto_include" \
  --python_out="$stage/ns3gym" "$root/model/messages.proto"

export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1704067200}
"$python" -m pip wheel --no-deps --no-build-isolation --wheel-dir "$output" "$stage"
