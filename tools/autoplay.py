#!/usr/bin/env python3
"""Headless smoke test: a bot plays a mode end to end and saves screenshots.

    python tools/autoplay.py shift --shots shots/
    python tools/autoplay.py education --chapter level2.json --shots shots/
    python tools/autoplay.py calibrate
    python tools/autoplay.py tutorial      # also checks the 10 answers: order, ids, contract
"""
import argparse
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game.app import App  # noqa: E402
from game.settings import SCALE  # noqa: E402
from main import parse  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["education", "shift", "calibrate", "tutorial"])
    p.add_argument("--chapter", default="level1.json")
    p.add_argument("--shots", default=None)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--max-steps", type=int, default=6000)
    a = p.parse_args()
    rng = random.Random(a.seed)
    app = App(parse(["--seed", str(a.seed)]))
    if a.mode == "education":
        from game.scenes.education import EducationScene
        app.switch(EducationScene(app, a.chapter))
        stop = ("ChapterSelect",)
    elif a.mode == "shift":
        from game.scenes.booth import start_shift
        start_shift(app)
        stop = ("ResultsScene", "TitleScene")
    elif a.mode == "tutorial":
        from game.providers import make_provider
        from game.scenes.calibrate import CalibrateScene
        tutorial = CalibrateScene(app, make_provider("tutorial"))
        app.switch(tutorial)
        stop = ("ResultsScene", "TitleScene")
    else:
        from game.scenes.calibrate import CalibrateScene
        app.switch(CalibrateScene(app))
        stop = ("ResultsScene", "TitleScene")
    shots = Path(a.shots) if a.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    last_kind, n_shot = None, 0
    for step in range(a.max_steps):
        scene = app.scene
        name = type(scene).__name__
        state = getattr(scene, "state", None) or getattr(scene, "mode", None) or getattr(scene, "page", "")
        kind = f"{name}_{state}"
        if shots and kind != last_kind:
            app.step([])
            for _ in range(300):  # let typing and slides finish so the shot is complete
                box = getattr(scene, "box", None)
                if (box is None or box.done) and getattr(scene, "state", "") not in ("arrive", "leave"):
                    break
                app.step([])
            pygame.image.save(app.window, str(shots / f"{a.mode}_{n_shot:03d}_{kind}.png"))
            n_shot += 1
        last_kind = kind
        if name in stop and step > 0:
            print(f"finished in {step} steps at {name}")
            break
        live = [b for b in scene.buttons if b.enabled] if scene.buttons else []
        if live:
            b = rng.choice(live)
            ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                    pos=(b.rect.centerx * SCALE, b.rect.centery * SCALE))
        elif getattr(scene, "state", None) == "walk" and hasattr(scene, "autopilot"):
            scene.autopilot()
            ev = None
        else:
            ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=0, unicode="z", scancode=0)
        app.step([ev] if ev else [])
        for _ in range(4):
            app.step([])
    else:
        print("bot did not finish")
        sys.exit(1)
    if a.mode == "tutorial":
        check_tutorial(tutorial.recorder.observations)
    from game import assets
    assets.write_missing_report()


def check_tutorial(observations):
    """The tutorial must give one answer per question, in the fixed order."""
    import json
    from game.settings import CONTENT_DIR
    expected = [s["scenario_id"] for s in
                json.loads((CONTENT_DIR / "calibration" / "tutorial.json").read_text())["scenarios"]]
    got = [o["scenario"]["scenario_id"] for o in observations]
    if got != expected:
        print(f"tutorial answers out of order or missing:\n  expected {expected}\n  got      {got}")
        sys.exit(1)
    if any(o["scenario"]["ext"]["phase"] != "tutorial" for o in observations):
        print("tutorial answers are not marked phase=tutorial")
        sys.exit(1)
    print(f"tutorial: {len(got)} answers in the fixed order")


if __name__ == "__main__":
    main()
