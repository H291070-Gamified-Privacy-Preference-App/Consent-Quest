"""Consent Quest prototype.

    python main.py                                  # normal play
    python main.py --seed 42                        # reproducible option order
    python main.py --provider generated --rounds 6  # Calibrate preview: generated deals
    python main.py --smoke-test                     # open, run ~3 s, quit (used by the .exe build)

The same flags work on ConsentQuest.exe.
"""
import argparse

from game.app import App


def parse(argv=None):
    p = argparse.ArgumentParser(description="Consent Quest prototype")
    p.add_argument("--provider", choices=["bank", "generated", "llm"], default="bank",
                   help="where Calibrate deals come from (llm currently falls back to bank)")
    p.add_argument("--rounds", type=int, default=None, help="number of Calibrate rounds (default 8)")
    p.add_argument("--seed", type=int, default=None, help="seed for option order (night choices, Calibrate)")
    p.add_argument("--smoke-test", action="store_true", help="start, run about 3 seconds, then quit")
    return p.parse_args(argv)


def smoke_test(args):
    """Open every mode briefly so a missing bundled file fails loudly, then quit.
    A windowed .exe has no console, so the result is written to output/smoke_test.txt."""
    import shutil
    import traceback

    from game.records import now
    from game.settings import OUTPUT_DIR

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result = OUTPUT_DIR / "smoke_test.txt"
    result.unlink(missing_ok=True)
    try:
        from game.scenes.booth import BoothScene
        from game.scenes.education import EducationScene
        from game.scenes.town import TownScene
        from game.shift import ShiftRun

        import pygame

        from game import assets

        app = App(args)
        for _ in range(60):  # title screen
            app.step(pygame.event.get())
        run = ShiftRun()
        for scene in (BoothScene(app, run), TownScene(app, run), EducationScene(app, "level1.json")):
            app.switch(scene)
            for _ in range(40):
                app.step(pygame.event.get())
        shutil.rmtree(run.recorder.dir, ignore_errors=True)  # don't leave an empty session behind
        assets.write_missing_report()
        pygame.quit()
        result.write_text(f"ok {now()}\n")
    except Exception:
        (OUTPUT_DIR / "smoke_test_error.txt").write_text(traceback.format_exc())
        raise


if __name__ == "__main__":
    args = parse()
    if args.smoke_test:
        smoke_test(args)
    else:
        App(args).run()
