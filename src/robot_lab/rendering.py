"""Only this module needs an OpenGL context."""

import platform
import time
from queue import SimpleQueue

import mujoco as mj
from PIL import Image


class Camera:
    def __init__(self, m, name):
        self.renderer = mj.Renderer(m, height=480, width=640)
        self.name = name

    def save(self, d, path):
        self.renderer.update_scene(d, camera=self.name)
        Image.fromarray(self.renderer.render()).save(path, compress_level=1)

    def close(self):
        self.renderer.close()


def view(m, factory, speed, camera):
    import mujoco.viewer

    keys = SimpleQueue()
    scene = mj.MjData(m)
    paused = False
    fixed = True
    print("Space pause/resume | N step | R restart | C camera", flush=True)
    with mujoco.viewer.launch_passive(m, scene, key_callback=keys.put) as window:

        def set_camera():
            with window.lock():
                window.cam.type = (
                    mj.mjtCamera.mjCAMERA_FIXED if fixed else mj.mjtCamera.mjCAMERA_FREE
                )
                window.cam.fixedcamid = m.camera(camera).id

        set_camera()
        stream = factory()
        end = False
        due = time.monotonic()
        while window.is_running():
            step = False
            while not keys.empty():
                key = keys.get()
                if key == 32:
                    paused = not paused
                    due = time.monotonic()
                elif key == 78 and paused:
                    step = True
                elif key == 82:
                    stream = factory()
                    paused = end = False
                    due = time.monotonic()
                elif key == 67:
                    fixed = not fixed
                    set_camera()
            now = time.monotonic()
            while not end and (step or (not paused and due <= now)):
                try:
                    data, status = next(stream)
                except StopIteration:
                    end = True
                    break
                if status:
                    print(status, flush=True)
                with window.lock():
                    scene.qpos[:] = data.qpos
                    scene.qvel[:] = data.qvel
                    scene.ctrl[:] = data.ctrl
                    scene.time = data.time
                    mj.mj_forward(m, scene)
                step = False
                due += m.opt.timestep / speed
            window.sync()
            time.sleep(0.008)


def backend():
    import os

    return os.getenv("MUJOCO_GL") or ("cgl" if platform.system() == "Darwin" else "glfw")
