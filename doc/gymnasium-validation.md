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

## 20 MHz mesh examples on ns-3.40

Both mesh scenarios use `SpectrumWifiPhy` with 802.11a, channel 40
(5200 MHz), a 20 MHz channel width and the default selected OFDM
rate of 9 Mbit/s. The `CcaEdThreshold` setting preserves the old
CCA energy-detection threshold of −82 dBm.

The local macOS validation used ns-3.40 and the same ns3gym 0.2.0
wheel and Gymnasium 1.4.0 as the ai1 smoke test. From the configured
ns-3.40 tree, the native build was:

```bash
./ns3 configure --enable-examples --enable-modules=opengym,wifi,internet,applications
cmake --build cmake-cache --parallel 4 --target linear-mesh linear-mesh-2
```

| Example | Python entry point | Simulated time | Agent steps | Result |
| --- | --- | ---: | ---: | --- |
| `linear-mesh` | `no_op.py --start=1 --iterations=1` | 10 s | 100 | Exit 0 at the simulation time limit |
| `linear-mesh-2` | `simple_test.py` | 10 s | 862 | Exit 0 at the simulation time limit |

Both entry points ran from their respective example directories.
For `no_op.py`, the test used a temporary copy with `port = 0` to
choose a free port because the configured port 5551 was occupied.
The no-op run reported zero packets received at the destination.
The event-based example used sampled actions, so its step count can
vary across runs. These are execution checks. The event-based run
still produced some queue observations above its declared bound of 100.

## Example regressions on ns-3.40

Local macOS testing used Python 3.12.7, Gymnasium 1.4.0, NumPy 2.2.6
and the wheel built from the example fixes. The existing Gymnasium
smoke test and the example regression script both passed.

From the configured ns-3.40 root with the wheel installed:

```bash
./ns3 configure --enable-examples \
  --enable-modules=opengym,wifi,internet,applications,flow-monitor,point-to-point-layout,point-to-point
cmake --build cmake-cache --parallel 8 --target \
  opengym opengym-2 interference-pattern linear-mesh linear-mesh-2 rl-tcp multi-agent
python contrib/opengym/test/smoke_ns340.py
python contrib/opengym/test/smoke_examples_ns340.py
```

The example script checks observations from reset through the final
step against each declared space. It checks delivery for the mesh
runs and ensures the interference scenario returns the last complete
observation at the time limit.

| Scenario | Configuration | Completed steps |
| --- | --- | ---: |
| `opengym` and `opengym-2` | 1 s each | 10 each |
| `interference-pattern` | 0.35 s, stopped between sensing batches | 3 |
| `linear-mesh` | 10 s, 10 m spacing, no-op actions | 100, 1,412 packets delivered |
| `linear-mesh-2` | 10 s, periodic steps | 100, 1,502 packets delivered |
| `linear-mesh-2` | 10 s, event-based steps | 997, 996 packets delivered |
| `rl-tcp` | 4 s, `TcpRl` | 663 |
| `rl-tcp` | 4 s, `TcpRlTimeBased` | 41 |

The TCP observations include the initial maximum unsigned 32-bit
slow-start threshold. The Python client maps an infinite integer
Box bound to the corresponding dtype limit because the float field
in the existing Protobuf schema cannot represent that integer exactly.

The updated `no_op.py --start=1 --iterations=1` also ran ten seconds
and reported 1,524 received packets with its default 10 m spacing.

### Two-agent run

Start the two agents and the simulator from the ns-3.40 root:

```bash
python contrib/opengym/examples/multi-agent/agent1.py --port 45555 &
agent1=$!
python contrib/opengym/examples/multi-agent/agent2.py --port 45556 &
agent2=$!
./ns3 run --no-build multi-agent -- --openGymPort=45555 --simTime=1 --simSeed=17
wait "$agent1"
wait "$agent2"
```

Both agents completed 10 steps and received 11 valid Dict observations
including the reset observation. The simulation and both agents exited
successfully at the time limit.

### Training smoke tests

Use TensorFlow 2.20.0, Keras 3 and Matplotlib for the training examples.
The mesh scripts also use SciPy when exporting plots and MATLAB data.
Run each command from the directory containing the script after building
the corresponding ns-3 scenario.

```bash
python cognitive-agent-v1.py --episodes 2 --max-steps 8 --no-plot
python dqn-agent-v1.py --episodes 2 --max-steps 8 --no-plot
python dqn-agent-v2.py --episodes 2 --max-steps 8 --no-plot
```

All three scripts completed two episodes locally with Keras 3.16.0.
These short runs exercise the TensorFlow training loop.
