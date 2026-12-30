"""Validate the single-agent examples from a configured ns-3.40 root."""

import numpy as np

from ns3gym.ns3env import Ns3Env


def check_episode(name, sim_args, action_override=None, require_delivery=False):
    env = Ns3Env(sim_name=name, simArgs=sim_args, simSeed=17, build=False, timeout_ms=10_000)
    try:
        observation, _ = env.reset()
        env.action_space.seed(17)
        assert env.observation_space.contains(observation), (name, observation)
        total_reward = 0.0
        for step in range(1, 20_001):
            action = env.action_space.sample() if action_override is None else action_override
            assert env.action_space.contains(action), (name, action)
            previous_observation = observation
            observation, reward, terminated, truncated, info = env.step(action)
            assert env.observation_space.contains(observation), (name, step, observation)
            assert isinstance(reward, float) and isinstance(info, dict)
            total_reward += reward
            if terminated or truncated:
                assert truncated and not terminated
                if name == "interference-pattern":
                    np.testing.assert_array_equal(observation, previous_observation)
                if require_delivery:
                    assert total_reward > 0, (name, "no packets delivered")
                print(f"{name} {sim_args}: {step} steps, total reward={total_reward}", flush=True)
                return
        raise AssertionError(f"{name} did not reach its time limit")
    finally:
        env.close()


def main():
    check_episode("opengym", {"--simTime": 1})
    check_episode("opengym-2", {"--simTime": 1})
    # Trigger the time limit after a sensing batch has been consumed.
    check_episode("interference-pattern", {"--simTime": 0.35}, action_override=3)
    check_episode(
        "linear-mesh", {"--simTime": 10, "--distance": 10},
        action_override=np.zeros(5, dtype=np.uint32), require_delivery=True,
    )
    for event_based in (0, 1):
        check_episode(
            "linear-mesh-2", {"--simTime": 10, "--eventBasedEnv": event_based},
            require_delivery=True,
        )
    for mode in ("TcpRl", "TcpRlTimeBased"):
        check_episode(
            "rl-tcp", {"--duration": 4, "--transport_prot": mode},
            action_override=np.array([65_535, 10_000], dtype=np.uint32),
        )


if __name__ == "__main__":
    main()
