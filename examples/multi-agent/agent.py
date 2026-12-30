"""Run one Gymnasium agent against a manually started ns-3 simulation."""

import argparse

from ns3gym.ns3env import Ns3Env


def main(default_port):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=default_port)
    args = parser.parse_args()
    env = Ns3Env(port=args.port, startSim=False)
    try:
        observation, _ = env.reset()
        print(f"Initial observation: {observation}")
        steps = 0
        while True:
            action = env.action_space.sample()
            observation, reward, terminated, truncated, info = env.step(action)
            steps += 1
            print(f"Step {steps}: {observation}, reward={reward}, info={info}")
            if terminated or truncated:
                print(f"Done after {steps} steps: terminated={terminated}, truncated={truncated}")
                break
    finally:
        env.close()
