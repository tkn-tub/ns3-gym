ns3-gym API guide
=================

ns3-gym connects an ns-3 simulation to a Python Gymnasium environment.
The scenario owns the simulated network, observations and reward.
The Python process selects actions and can use any compatible agent.

Build the C++ module and the Python wheel using the
`installation guide <../README.md#install-and-run>`_. The reference
configuration for this checkout is ns-3.40 with Python 3.12.
The module must be placed under ``contrib/opengym`` in the ns-3 tree.

Control loop
------------

The C++ ``OpenGymInterface`` connects to the Python client's loopback
endpoint using ZeroMQ REQ/REP. The first message advertises the action
and observation spaces. Later messages carry observations, rewards,
scenario information and actions using the schema in ``model/messages.proto``.
The module supports discrete, box, tuple and dictionary spaces. Each
observation must match the declared space, including its type, shape
and bounds.

The scenario chooses when to notify the interface. A periodic example can
schedule notifications with ``Simulator::Schedule()``. An event-driven
example can notify from an ns-3 trace callback. At a notification, ns-3
sends the state and waits for the agent's response before continuing.
Time spent waiting for Python does not advance simulated time. To model
a delayed action, schedule its effects in the ns-3 scenario.

C++ scenario interface
----------------------

Create an ``OpenGymInterface`` with the selected port and register the
scenario's callbacks. The callback signatures are:

.. code-block:: cpp

   Ptr<OpenGymSpace> GetObservationSpace();
   Ptr<OpenGymSpace> GetActionSpace();
   Ptr<OpenGymDataContainer> GetObservation();
   float GetReward();
   bool GetGameOver();
   std::string GetExtraInfo();
   bool ExecuteActions(Ptr<OpenGymDataContainer> action);

Use the corresponding ``SetGet*Cb()`` methods and
``SetExecuteActionsCb()``. Call ``NotifyCurrentState()`` when a new state
is ready and ``NotifySimulationEnd()`` after ``Simulator::Run()``.

Alternatively, subclass ``OpenGymEnv`` and implement the same methods.
Attach the instance with ``SetOpenGymInterface()`` and call
``Notify()`` and ``NotifySimulationEnd()`` on the environment.
The `opengym scenario <../examples/opengym/sim.cc>`_ shows direct
callback registration. The `opengym-2 scenario <../examples/opengym-2/sim.cc>`_
shows the subclass approach.

Python API and process lifecycle
--------------------------------

Use ``Ns3Env(sim_name="opengym", build=False)`` from the ns-3 root
to run a prebuilt example. The constructor starts the simulator and
receives its spaces and initial state. Call ``reset()`` before the
first step.

* ``reset(seed=..., options=...)`` returns the initial observation and
  an info dictionary. A seeded reset of an automatically launched
  simulation derives the scenario's ``--simSeed`` from Gymnasium's
  RNG. The scenario must use that argument for reproducible ns-3
  randomness. The chosen value is available in ``info["ns3_seed"]``.
* ``step(action)`` returns the observation, reward, ``terminated``,
  ``truncated`` and info. Scenario game over sets ``terminated``.
  Reaching the simulation time limit sets ``truncated``.
* If the scenario supplies an info string, the client exposes it in
  ``info["ns3_info"]``. Always use ``close()`` to release the port
  and finish an automatically launched simulation.

With ``startSim=True`` and ``port=0``, Python chooses a free loopback
port. Pass an explicit ``port`` with ``startSim=False`` and launch
the scenario with the same ``--openGymPort``. In this mode, set the
seed on the ns-3 command line and start a fresh process for each
subsequent episode. A missing simulator reply raises a timeout or
process-exit error. Set ``timeout_ms`` if a scenario legitimately
takes longer to reach the next decision point.

The `TCP agent <../examples/rl-tcp/test_tcp.py>`_ shows both startup
modes. With ``--start=0``, it resets once per episode. See the
`two-terminal commands <../README.md#tcp-congestion-control>`_.

The `multi-agent example <../examples/multi-agent/>`_ runs two
interfaces with consecutive ports in the same ns-3 process. Each
Python agent must be active for the shared simulation to advance.

Examples and validation
-----------------------

The `example index <../README.md#examples>`_ covers channel selection,
mesh contention, two-agent control and TCP congestion control.
The `validation notes <gymnasium-validation.md>`_ include the wheel
comparison, Gymnasium and ns-3.40 smoke tests, example runs and the
200-episode cognitive-radio training result.
