# Gymnasium validation on ai1

The ns-3.40 smoke test used Python 3.12.16 in an isolated virtual
environment created with the interpreter from Conda `sionna220`.
The native build used GCC 14.2.0, CMake 3.31.6, ZeroMQ 4.3.5 and
Protobuf 27.1. The installed Python wheel used Gymnasium 1.4.0,
NumPy 2.6.0, pyzmq 27.3.0 and Protobuf 6.31.1.

## Reproduce the checks

From the ns-3.40 root with ns3-gym under `contrib/opengym`, activate
the isolated Python environment and run:

```bash
./ns3 configure --enable-examples --enable-modules=opengym
cmake --build cmake-cache --parallel 4 --target opengym
python -m pip install -r contrib/opengym/tools/wheel-build-requirements.txt
PYTHON=python bash contrib/opengym/tools/build-wheel.sh "$PWD/wheel-a"
PYTHON=python bash contrib/opengym/tools/build-wheel.sh "$PWD/wheel-b"
cmp wheel-a/*.whl wheel-b/*.whl
sha256sum wheel-a/*.whl wheel-b/*.whl
python -m pip install wheel-a/*.whl
python -m pip check
python contrib/opengym/test/smoke_ns340.py
```

With only the OpenGym module enabled, the ns-3.40 wrapper selected
`contrib_opengym_examples_opengym`, which Ninja did not recognize.
The commands above build the CMake target `opengym` directly. The
smoke test launches the resulting executable through `ns3 run --no-build`.

## Results

- The two independent builds of `ns3gym-0.2.0-py3-none-any.whl`
  were byte-identical. Both had SHA-256
  `396ee73e94bdd6a1f0713cfc980ff9bf1dd199e26f4eff3eaad2396a1f35434c`.
  Installation and `pip check` passed.
- The installed wheel exchanged observations and actions with ns-3.40.
  Repeated episodes with the same seed produced identical observations.
  Gymnasium's environment checker passed.
- The simulation time limit yielded `truncated=True`. The scenario's
  explicit terminal condition yielded `terminated=True`.

The logs are on ai1 in `/scratch/zubow/ns3gym-gymnasium.obh9x1/`.
See `native-retry.log` for the successful native build and
`final-wheel-smoke.log` for the final wheel comparison and smoke test.
