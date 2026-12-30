"""Run from the root of a configured ns-3.40 tree with the wheel installed."""

import numpy as np
from gymnasium.utils.env_checker import check_env

from ns3gym.ns3env import Ns3Env


def episode(env, seed):
    observation, info = env.reset(seed=seed)
    assert env.observation_space.contains(observation)
    assert isinstance(info["ns3_info"], str)
    trace = [observation.copy()]
    for _ in range(20):
        observation, reward, terminated, truncated, info = env.step(0)
        assert env.observation_space.contains(observation)
        assert isinstance(reward, float)
        trace.append(observation.copy())
        if terminated or truncated:
            return trace, terminated, truncated
    raise AssertionError("Episode did not end")


def main():
    env = Ns3Env(sim_name="opengym", build=False, simArgs={"--simTime": 0.35}, timeout_ms=30_000)
    try:
        first, terminated, truncated = episode(env, 17)
        assert not terminated and truncated
        second, _, _ = episode(env, 17)
        assert len(first) == len(second)
        for actual, expected in zip(second, first):
            np.testing.assert_array_equal(actual, expected)
        check_env(env, skip_render_check=True)
    finally:
        env.close()
        env.close()

    env = Ns3Env(sim_name="opengym", build=False, simArgs={"--endAfterSteps": 2}, timeout_ms=30_000)
    try:
        _, terminated, truncated = episode(env, 17)
        assert terminated and not truncated
    finally:
        env.close()
    print("ns-3.40 smoke passed: deterministic replay, Gymnasium, time limit and terminal state")


if __name__ == "__main__":
    main()
