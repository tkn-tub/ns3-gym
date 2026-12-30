"""Locate and launch an ns-3 simulation without changing the caller's directory."""

from pathlib import Path
import shlex
import subprocess


def find_ns3_path(cwd):
    directory = Path(cwd).resolve()
    for parent in (directory, *directory.parents):
        candidate = parent / "ns3"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"No ns-3 launcher found above {directory}")


def build_ns3_project(debug=True):
    launcher = find_ns3_path(Path.cwd())
    subprocess.run([str(launcher), "build"], cwd=launcher.parent, check=True,
                   stdout=None if debug else subprocess.DEVNULL)


def start_sim_script(port, sim_seed, sim_args, debug, sim_name=None, *, build=True):
    launcher = find_ns3_path(Path.cwd())
    scenario = sim_name or Path.cwd().name
    arguments = [f"--openGymPort={port}", f"--simSeed={sim_seed}"]
    arguments.extend(f"{key}={value}" for key, value in sim_args.items())
    command = [str(launcher), "run"]
    if not build:
        command.append("--no-build")
    command.extend([scenario, "--", *arguments])
    if debug:
        print("Starting ns-3:", shlex.join(command), flush=True)
    return subprocess.Popen(command, cwd=launcher.parent, start_new_session=True)
