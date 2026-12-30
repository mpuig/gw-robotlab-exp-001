"""Open a real passive viewer briefly. Exercise the queue without OS key injection."""

import threading
from unittest.mock import patch

import mujoco.viewer

from robot_lab.cli import main

launch = mujoco.viewer.launch_passive


def brief(*args, **kwargs):
    handle = launch(*args, **kwargs)
    print("Passive window running:", handle.is_running(), flush=True)
    for delay, key in [(0.3, 32), (0.45, 78), (0.6, 67), (0.9, 82)]:
        threading.Timer(delay, kwargs["key_callback"], args=(key,)).start()
    threading.Timer(4, handle.close).start()
    return handle


with patch.object(mujoco.viewer, "launch_passive", brief):
    raise SystemExit(main(["view", "--speed", "4"]))
