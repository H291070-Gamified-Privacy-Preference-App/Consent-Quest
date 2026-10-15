#!/usr/bin/env python3
"""Headless smoke test: a bot plays a mode end to end and saves screenshots.

    python tools/autoplay.py extraction --shots shots/
    python tools/autoplay.py education --shots shots/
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
from main import parse  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["education", "extraction"])
    p.add_argument("--shots", default=None)
    p.add_argument("--every", type=int, default=0, help="also screenshot every N bot steps")
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    rng = random.Random(a.seed)
    app = App(parse(["--seed", str(a.seed)]))
    if a.mode == "education":
        from game.scenes.education import EducationScene
        app.switch(EducationScene(app, "level1.json"))
    else:
        from game.scenes.extraction import ExtractionScene
        app.switch(ExtractionScene(app))
    shots = Path(a.shots) if a.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    start_scene = app.scene
    last_kind, n_shot = None, 0
    for step in range(4000):
        scene = app.scene
        kind = getattr(scene, "mode", None) or getattr(scene, "phase", None)
        kind = f"{type(scene).__name__}:{kind}"
        if shots and (kind != last_kind or (a.every and step % a.every == 0)):
            for _ in range(200):  # let the typewriter finish so the shot shows full text
                if getattr(getattr(scene, "dialogue", None), "done", True):
                    break
                app.step([])
            pygame.image.save(app.screen, str(shots / f"{a.mode}_{n_shot:03d}_{kind.replace(':', '_')}.png"))
            n_shot += 1
        last_kind = kind
        if scene is not start_scene and type(scene).__name__ in ("TitleScene", "ResultsScene"):
            print(f"finished in {step} steps at {type(scene).__name__}")
            break
        live = [b for b in scene.buttons if b.enabled]
        if live:
            b = rng.choice(live)
            ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=b.rect.center)
        else:
            ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ", scancode=0)
        app.step([ev])
        for _ in range(25):  # let pauses / typing advance
            app.step([])
    else:
        print("bot did not finish")
        sys.exit(1)
    from game import assets
    assets.write_missing_report()


if __name__ == "__main__":
    main()
