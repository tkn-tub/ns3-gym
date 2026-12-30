import os
import signal
import subprocess

import gymnasium as gym
from gymnasium import spaces
import numpy as np
import zmq

from ns3gym import messages_pb2 as pb
from ns3gym.start_sim import start_sim_script


__author__ = "Piotr Gawlowicz"
__copyright__ = "Copyright (c) 2018, Technische Universität Berlin"
__email__ = "gawlowicz@tkn.tu-berlin.de"


BOX_DTYPES = {
    pb.INT: np.dtype("int32"),
    pb.UINT: np.dtype("uint32"),
    pb.FLOAT: np.dtype("float32"),
    pb.DOUBLE: np.dtype("float64"),
}


class Ns3ZmqBridge:
    """docstring for Ns3ZmqBridge"""
    def __init__(self, port, start_sim, seed, sim_args, debug, timeout_ms, sim_name, build):
        self.socket = zmq.Context.instance().socket(zmq.REP)
        self.socket.setsockopt(zmq.LINGER, 0)
        self.socket.setsockopt(zmq.RCVTIMEO, timeout_ms)
        self.socket.setsockopt(zmq.SNDTIMEO, timeout_ms)
        self.ns3Process = None
        self.newStateRx = False
        self.forceEnvStop = False
        self.gameOver = False
        self.gameOverReason = None
        try:
            if port:
                self.socket.bind(f"tcp://127.0.0.1:{port}")
            elif start_sim:
                port = self.socket.bind_to_random_port("tcp://127.0.0.1")
            else:
                raise ValueError("An explicit port is required for an externally started simulator")
            if start_sim:
                self.ns3Process = start_sim_script(port, seed, sim_args, debug, sim_name, build=build)
        except BaseException:
            self.socket.close()
            raise

    def close(self):
        if self.socket.closed:
            return
        try:
            if self.newStateRx and not self.gameOver:
                self.send_close_command()
        finally:
            self.socket.close()
            if self.ns3Process is not None:
                try:
                    self.ns3Process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(self.ns3Process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    self.ns3Process.wait()

    def _receive(self):
        try:
            return self.socket.recv()
        except zmq.Again as exc:
            status = self.ns3Process.poll() if self.ns3Process is not None else None
            if status is not None:
                raise RuntimeError(f"ns-3 exited with status {status} before replying") from exc
            raise TimeoutError("Timed out waiting for an ns-3 message") from exc

    def _create_space(self, spaceDesc):
        space = None
        if (spaceDesc.type == pb.Discrete):
            discreteSpacePb = pb.DiscreteSpace()
            spaceDesc.space.Unpack(discreteSpacePb)
            space = spaces.Discrete(discreteSpacePb.n)

        elif (spaceDesc.type == pb.Box):
            boxSpacePb = pb.BoxSpace()
            spaceDesc.space.Unpack(boxSpacePb)
            low = boxSpacePb.low
            high = boxSpacePb.high
            shape = tuple(boxSpacePb.shape)
            mtype = BOX_DTYPES[boxSpacePb.dtype]
            if np.issubdtype(mtype, np.integer):
                limits = np.iinfo(mtype)
                if np.isneginf(low):
                    low = int(limits.min)
                if np.isposinf(high):
                    high = int(limits.max)

            space = spaces.Box(low=low, high=high, shape=shape, dtype=mtype)

        elif (spaceDesc.type == pb.Tuple):
            mySpaceList = []
            tupleSpacePb = pb.TupleSpace()
            spaceDesc.space.Unpack(tupleSpacePb)

            for pbSubSpaceDesc in tupleSpacePb.element:
                subSpace = self._create_space(pbSubSpaceDesc)
                mySpaceList.append(subSpace)

            mySpaceTuple = tuple(mySpaceList)
            space = spaces.Tuple(mySpaceTuple)

        elif (spaceDesc.type == pb.Dict):
            mySpaceDict = {}
            dictSpacePb = pb.DictSpace()
            spaceDesc.space.Unpack(dictSpacePb)

            for pbSubSpaceDesc in dictSpacePb.element:
                subSpace = self._create_space(pbSubSpaceDesc)
                mySpaceDict[pbSubSpaceDesc.name] = subSpace

            space = spaces.Dict(mySpaceDict)

        return space

    def initialize_env(self, stepInterval):
        request = self._receive()
        simInitMsg = pb.SimInitMsg()
        simInitMsg.ParseFromString(request)

        self._action_space = self._create_space(simInitMsg.actSpace)
        self._observation_space = self._create_space(simInitMsg.obsSpace)

        reply = pb.SimInitAck()
        reply.done = True
        reply.stopSimReq = False
        replyMsg = reply.SerializeToString()
        self.socket.send(replyMsg)
        return True

    def get_action_space(self):
        return self._action_space

    def get_observation_space(self):
        return self._observation_space

    def force_env_stop(self):
        self.forceEnvStop = True

    def rx_env_state(self):
        if self.newStateRx:
            return

        request = self._receive()
        envStateMsg = pb.EnvStateMsg()
        envStateMsg.ParseFromString(request)

        self.obsData = self._create_data(envStateMsg.obsData)
        self.reward = envStateMsg.reward
        self.gameOver = envStateMsg.isGameOver
        self.gameOverReason = envStateMsg.reason

        if self.gameOver:
            self.send_close_command()
        else:
            self.newStateRx = True
        self.extraInfo = {"ns3_info": envStateMsg.info} if envStateMsg.info else {}

    def send_close_command(self):
        reply = pb.EnvActMsg()
        reply.stopSimReq = True

        replyMsg = reply.SerializeToString()
        self.socket.send(replyMsg)
        self.newStateRx = False
        return True

    def send_actions(self, actions):
        reply = pb.EnvActMsg()

        actionMsg = self._pack_data(actions, self._action_space)
        reply.actData.CopyFrom(actionMsg)

        reply.stopSimReq = False
        if self.forceEnvStop:
            reply.stopSimReq = True

        replyMsg = reply.SerializeToString()
        self.socket.send(replyMsg)
        self.newStateRx = False
        return True

    def step(self, actions):
        # exec actions for current state
        self.send_actions(actions)
        # get result of above actions
        self.rx_env_state()

    def is_game_over(self):
        return self.gameOver

    def _create_data(self, dataContainerPb):
        if (dataContainerPb.type == pb.Discrete):
            discreteContainerPb = pb.DiscreteDataContainer()
            dataContainerPb.data.Unpack(discreteContainerPb)
            data = discreteContainerPb.data
            return data

        if (dataContainerPb.type == pb.Box):
            boxContainerPb = pb.BoxDataContainer()
            dataContainerPb.data.Unpack(boxContainerPb)
            # print(boxContainerPb.shape, boxContainerPb.dtype, boxContainerPb.uintData)

            if boxContainerPb.dtype == pb.INT:
                data = boxContainerPb.intData
            elif boxContainerPb.dtype == pb.UINT:
                data = boxContainerPb.uintData
            elif boxContainerPb.dtype == pb.DOUBLE:
                data = boxContainerPb.doubleData
            else:
                data = boxContainerPb.floatData

            return np.asarray(data, dtype=BOX_DTYPES[boxContainerPb.dtype]).reshape(
                tuple(boxContainerPb.shape)
            )

        elif (dataContainerPb.type == pb.Tuple):
            tupleDataPb = pb.TupleDataContainer()
            dataContainerPb.data.Unpack(tupleDataPb)

            myDataList = []
            for pbSubData in tupleDataPb.element:
                subData = self._create_data(pbSubData)
                myDataList.append(subData)

            data = tuple(myDataList)
            return data

        elif (dataContainerPb.type == pb.Dict):
            dictDataPb = pb.DictDataContainer()
            dataContainerPb.data.Unpack(dictDataPb)

            myDataDict = {}
            for pbSubData in dictDataPb.element:
                subData = self._create_data(pbSubData)
                myDataDict[pbSubData.name] = subData

            data = myDataDict
            return data

    def get_obs(self):
        return self.obsData

    def get_reward(self):
        return self.reward

    def get_extra_info(self):
        return self.extraInfo

    def _pack_data(self, actions, spaceDesc):
        dataContainer = pb.DataContainer()

        spaceType = spaceDesc.__class__

        if spaceType == spaces.Discrete:
            dataContainer.type = pb.Discrete
            discreteContainerPb = pb.DiscreteDataContainer()
            discreteContainerPb.data = actions
            dataContainer.data.Pack(discreteContainerPb)

        elif spaceType == spaces.Box:
            dataContainer.type = pb.Box
            boxContainerPb = pb.BoxDataContainer()
            values = np.asarray(actions, dtype=spaceDesc.dtype)
            boxContainerPb.shape.extend(values.shape)
            dtype = next(key for key, value in BOX_DTYPES.items() if value == values.dtype)
            boxContainerPb.dtype = dtype
            field = {pb.INT: "intData", pb.UINT: "uintData",
                     pb.FLOAT: "floatData", pb.DOUBLE: "doubleData"}[dtype]
            getattr(boxContainerPb, field).extend(values.ravel().tolist())

            dataContainer.data.Pack(boxContainerPb)

        elif spaceType == spaces.Tuple:
            dataContainer.type = pb.Tuple
            tupleDataPb = pb.TupleDataContainer()

            spaceList = spaceDesc.spaces
            subDataList = []
            for subAction, subActSpaceType in zip(actions, spaceList):
                subData = self._pack_data(subAction, subActSpaceType)
                subDataList.append(subData)

            tupleDataPb.element.extend(subDataList)
            dataContainer.data.Pack(tupleDataPb)

        elif spaceType == spaces.Dict:
            dataContainer.type = pb.Dict
            dictDataPb = pb.DictDataContainer()

            subDataList = []
            for name, space in spaceDesc.spaces.items():
                subData = self._pack_data(actions[name], space)
                subData.name = name
                subDataList.append(subData)

            dictDataPb.element.extend(subDataList)
            dataContainer.data.Pack(dictDataPb)

        return dataContainer


class Ns3Env(gym.Env):
    """Gymnasium environment backed by one ns-3 process per episode."""

    metadata = {"render_modes": []}

    def __init__(self, stepTime=0, port=0, startSim=True, simSeed=0, simArgs=None,
                 debug=False, *, timeout_ms=120_000, sim_name=None, build=True):
        self.stepTime = stepTime
        self.port = int(port)
        self.startSim = startSim
        self.simSeed = simSeed
        self.simArgs = dict(simArgs or {})
        self.debug = debug
        self.timeout_ms = timeout_ms
        self.sim_name = sim_name
        self.build = build
        if timeout_ms <= 0:
            raise ValueError("timeout_ms must be positive")
        self.ns3ZmqBridge = None
        self._initial_state = self._start_episode(seed=None)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        if not self.startSim and seed is not None:
            raise ValueError("Set the seed on the external ns-3 process")
        initial_state, self._initial_state = self._initial_state, None
        if initial_state is not None and seed is None:
            return initial_state
        self.close()
        return self._start_episode(seed)

    def _start_episode(self, seed):
        if seed is not None:
            simulator_seed = int(self.np_random.integers(1, 2**32))
        elif self.simSeed:
            simulator_seed = self.simSeed
        else:
            simulator_seed = int(self.np_random.integers(1, 2**32))

        self.ns3ZmqBridge = Ns3ZmqBridge(
            self.port, self.startSim, simulator_seed, self.simArgs, self.debug,
            self.timeout_ms, self.sim_name, self.build,
        )
        try:
            bridge = self.ns3ZmqBridge
            bridge.initialize_env(self.stepTime)
            self.action_space = bridge.get_action_space()
            self.observation_space = bridge.get_observation_space()
            bridge.rx_env_state()
            info = bridge.get_extra_info()
            if self.startSim:
                info["ns3_seed"] = simulator_seed
            return bridge.get_obs(), info
        except BaseException:
            self.close()
            raise

    def step(self, action):
        bridge = self.ns3ZmqBridge
        if self._initial_state is not None or bridge is None or bridge.is_game_over():
            raise gym.error.ResetNeeded("Call reset() before step()")
        try:
            bridge.step(action)
        except (TimeoutError, RuntimeError, zmq.ZMQError):
            self.close()
            raise
        terminated = bridge.is_game_over() and bridge.gameOverReason == pb.EnvStateMsg.GameOver
        truncated = bridge.is_game_over() and bridge.gameOverReason == pb.EnvStateMsg.SimulationEnd
        return bridge.get_obs(), float(bridge.get_reward()), terminated, truncated, bridge.get_extra_info()

    def get_random_action(self):
        return self.action_space.sample()

    def close(self):
        self._initial_state = None
        bridge, self.ns3ZmqBridge = self.ns3ZmqBridge, None
        if bridge is not None:
            bridge.close()
