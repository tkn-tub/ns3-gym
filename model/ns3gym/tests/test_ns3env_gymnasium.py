import sys
from unittest.mock import MagicMock

import ns3gym
import pytest
from gymnasium import spaces

sys.modules['ns3gym.messages_pb2'] = MagicMock()
sys.modules['ns3gym.start_sim'] = MagicMock()

from ns3gym import ns3env


def make_bridge():
    bridge = MagicMock()
    bridge.get_action_space.return_value = spaces.Discrete(4)
    bridge.get_observation_space.return_value = spaces.Discrete(10)
    bridge.get_obs.return_value = 5
    bridge.get_reward.return_value = 1.0
    bridge.is_game_over.return_value = False
    bridge.get_extra_info.return_value = {}
    return bridge


def make_env(monkeypatch):
    bridge = make_bridge()
    monkeypatch.setattr(ns3env, 'Ns3ZmqBridge', MagicMock(return_value=bridge))
    return ns3env.Ns3Env(), bridge


@pytest.mark.parametrize('raw,expected', [
    ('', {}),
    ({'a': 1}, {'a': 1}),
    ('info', {'info': 'info'}),
])
def test_rx_env_state_info_is_dict(raw, expected):
    bridge = make_bridge()
    bridge.newStateRx = False
    bridge.gameOver = False
    msg = MagicMock()
    msg.info = raw
    msg.isGameOver = False
    sys.modules['ns3gym.messages_pb2'].EnvStateMsg.return_value = msg
    ns3env.Ns3ZmqBridge.rx_env_state(bridge)
    assert bridge.extraInfo == expected


def test_reset_returns_obs_info_tuple(monkeypatch):
    env, bridge = make_env(monkeypatch)
    obs, info = env.reset(seed=42)
    assert env.observation_space.contains(obs)
    assert isinstance(info, dict)


def test_step_returns_gymnasium_5_tuple(monkeypatch):
    env, bridge = make_env(monkeypatch)
    result = env.step(0)
    assert len(result) == 5
    obs, reward, terminated, truncated, info = result
    assert env.observation_space.contains(obs)
    assert isinstance(terminated, bool)
    assert truncated is False
    assert isinstance(info, dict)
