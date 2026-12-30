# ns3-gym

ns3-gym connects [ns-3](https://www.nsnam.org/) simulations to
[Gymnasium](https://gymnasium.farama.org/) for reinforcement learning in
networking. The C++ scenario defines observations, actions and rewards. The
Python agent interacts with it over ZeroMQ and Protobuf.

This checkout contains the Gymnasium API and was validated with **ns-3.40 and
Python 3.12**. See the [API guide](doc/opengym.rst) and
[validation notes](doc/gymnasium-validation.md) for the interface, test commands
and results.

## Install and run

On Debian or Ubuntu, install the native build dependencies. Use a Python 3.12
interpreter with virtual environment support for the steps below.

```bash
sudo apt-get update
sudo apt-get install build-essential cmake ninja-build pkg-config \
  libzmq3-dev cppzmq-dev libprotobuf-dev protobuf-compiler
```

Download ns-3.40 and place the ns3-gym checkout under `contrib/opengym`.
Set `NS3GYM_CHECKOUT` to an absolute path or Git URL containing this version
of the module.

```bash
curl -fLO https://www.nsnam.org/releases/ns-allinone-3.40.tar.bz2
tar -xjf ns-allinone-3.40.tar.bz2
cd ns-allinone-3.40/ns-3.40
git clone "$NS3GYM_CHECKOUT" contrib/opengym
./ns3 configure --enable-examples --enable-modules=opengym
cmake --build cmake-cache --target opengym
```

Build and install the Python wheel from the same Protobuf schema used by the
native module. The wheel includes the generated Python bindings.

```bash
python3.12 -m venv .venv-ns3gym
source .venv-ns3gym/bin/activate
python -m pip install -r contrib/opengym/tools/wheel-build-requirements.txt
PYTHON=python bash contrib/opengym/tools/build-wheel.sh "$PWD/dist"
python -m pip install dist/ns3gym-*.whl
python -m pip check
python contrib/opengym/test/smoke_ns340.py
```

To build the other example targets, configure ns-3 with the modules listed in
the [example regression commands](doc/gymnasium-validation.md#example-regressions-on-ns-340).

## Python interface

Run from the ns-3 root after building `opengym` and activating the environment.

```python
from ns3gym.ns3env import Ns3Env

env = Ns3Env(sim_name="opengym", build=False)
try:
    observation, info = env.reset(seed=17)
    while True:
        action = env.action_space.sample()
        observation, reward, terminated, truncated, info = env.step(action)
        if terminated or truncated:
            break
finally:
    env.close()
```

A scenario's game-over condition terminates the task. Reaching the ns-3
simulation time limit truncates it. A scenario can also supply diagnostic text
in `info["ns3_info"]`. For callback registration, process lifecycle and external
simulation startup, see the [API guide](doc/opengym.rst).

## Examples

| Example | What it demonstrates |
| --- | --- |
| [`opengym`](examples/opengym/) and [`opengym-2`](examples/opengym-2/) | Minimal environments using a vector observation and discrete action, or structured observations and actions. |
| [`interference-pattern`](examples/interference-pattern/) | Learning to select a clear channel under periodic interference. |
| [`linear-mesh`](examples/linear-mesh/) and [`linear-mesh-2`](examples/linear-mesh-2/) | Contention-window control in a multihop WLAN with periodic or event-driven agent steps. |
| [`multi-agent`](examples/multi-agent/) | Two Gymnasium clients connected to separate interfaces in one ns-3 simulation. |
| [`rl-tcp`](examples/rl-tcp/) | Event-based and time-based TCP congestion control, including a Python NewReno agent. |

### Cognitive radio

A periodic interferer sweeps four 20 MHz channels, one per 100 ms slot.
The `WaveformGenerator` produces the interference and `SpectrumAnalyzer`
measures channel occupancy. The agent observes the current slot and chooses
a channel for the next one. A clear slot gives reward +1 and a collision
gives −1. Three collisions in the last ten slots trigger game over.

![Interferer occupancy over eight slots. Channels 0, 1, 2 and 3 are occupied in order, and the sweep repeats every 400 ms.](doc/figures/interferer-pattern.png)

The seeded 200-episode ns-3.40 run first reached the simulation time limit in
episode 27. All of the last 20 episodes reached it at 99 steps, with a mean
cumulative reward of 97.6. See the [learning validation](doc/gymnasium-validation.md#cognitive-radio-learning)
for the model comparison and reproduction commands.

![Cognitive radio learning over 200 episodes, with episode length and cumulative reward plotted separately](doc/figures/cognitive-radio-learning.png)

### TCP congestion control

`TcpRl` exchanges observations and actions on TCP events.
`TcpRlTimeBased` does so at periodic control steps. In both cases the agent
can set the congestion window and slow-start threshold.
The [Python NewReno agent](examples/rl-tcp/tcp_newreno.py) is an example of a
congestion-control policy implemented on this interface.

After building the `rl-tcp` target, run the supplied NewReno agent with
the Python environment active. It starts the simulator for one episode.

```bash
cd contrib/opengym/examples/rl-tcp
python test_tcp.py --start=1 --iterations=1
```

For a separately started simulator, use the same port for both
processes and run the commands below from the ns-3 root in two terminals.

```bash
# Agent terminal
python contrib/opengym/examples/rl-tcp/test_tcp.py --start=0 --port=45558 --iterations=1

# Simulator terminal
./ns3 run --no-build rl-tcp -- --transport_prot=TcpRl --openGymPort=45558 --simSeed=12
```

See the [agent script checks](doc/gymnasium-validation.md#standalone-agent-scripts)
for the validated external TCP startup and the mesh agent commands.

## Citation and contact

For research using ns3-gym, cite
[*ns-3 meets OpenAI Gym: The Playground for Machine Learning in Networking Research*](https://www.tkn.tu-berlin.de/fileadmin/fg112/Papers/2019/gawlowicz19_mswim.pdf).

```bibtex
@inproceedings{ns3gym,
  author    = {Gaw{\l}owicz, Piotr and Zubow, Anatolij},
  title     = {ns-3 meets OpenAI Gym: The Playground for Machine Learning in Networking Research},
  booktitle = {ACM International Conference on Modeling, Analysis and Simulation of Wireless and Mobile Systems (MSWiM)},
  year      = {2019},
  address   = {Miami Beach, USA}
}
```

Piotr Gawlowicz and Anatolij Zubow are the TU Berlin project contacts
(`gawlowicz@tkn.tu-berlin.de`, `zubow@tkn.tu-berlin.de`).
