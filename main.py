"""Consent Quest prototype.

    python main.py                                  # normal play
    python main.py --seed 42                        # reproducible option order
    python main.py --provider generated --rounds 6  # Calibrate preview: generated deals
    python main.py --smoke-test                     # open, run ~3 s, quit (used by the .exe build)
    python main.py --tutorial                       # straight into the 10 tutorial questions, then quit
    python main.py --tutorial --output DIR --subject u_123   # as the Privacy Layer app runs it

The same flags work on the built game (ConsentQuest.exe, ConsentQuest.app).
"""
import argparse
import os


def parse(argv=None):
    p = argparse.ArgumentParser(description="Consent Quest prototype")
    p.add_argument("--provider", choices=["bank", "generated", "llm"], default="bank",
                   help="where Calibrate deals come from (llm currently falls back to bank)")
    p.add_argument("--rounds", type=int, default=None, help="number of Calibrate rounds (default 8)")
    p.add_argument("--seed", type=int, default=None, help="seed for option order (night choices, Calibrate)")
    p.add_argument("--smoke-test", action="store_true", help="start, run about 3 seconds, then quit")
    p.add_argument("--tutorial", action="store_true",
                   help="open straight into the 10 tutorial questions and quit when they are answered")
    p.add_argument("--output", default=None, help="folder for the answers (default: output/ next to the game)")
    p.add_argument("--subject", default=None, help="player id to write on every answer (default: this machine's)")
    return p.parse_args(argv)


def apply_overrides(args):
    """--output and --subject go to the environment before the game modules load
    (game/settings.py reads CQ_OUTPUT_DIR and CQ_SUBJECT_ID)."""
    if args.output:
        os.environ["CQ_OUTPUT_DIR"] = os.path.abspath(args.output)
    if args.subject:
        os.environ["CQ_SUBJECT_ID"] = args.subject


def smoke_test(args):
    """Open every mode briefly so a missing bundled file fails loudly, then quit.
    A windowed .exe has no console, so the result is written to output/smoke_test.txt."""
    import shutil
    import traceback

    from game.app import App
    from game.records import now
    from game.settings import OUTPUT_DIR

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result = OUTPUT_DIR / "smoke_test.txt"
    result.unlink(missing_ok=True)
    try:
        from game.providers import make_provider
        from game.scenes.booth import BoothScene
        from game.scenes.calibrate import CalibrateScene
        from game.scenes.education import EducationScene
        from game.scenes.town import TownScene
        from game.shift import ShiftRun

        import pygame

        from game import assets

        app = App(args)
        for _ in range(60):  # title screen
            app.step(pygame.event.get())
        run = ShiftRun()
        tutorial = CalibrateScene(app, make_provider("tutorial"))
        for scene in (BoothScene(app, run), TownScene(app, run), EducationScene(app, "level1.json"), tutorial):
            app.switch(scene)
            for _ in range(40):
                app.step(pygame.event.get())
        tutorial.intro = []
        tutorial._next()  # draw a question card too, not only the intro
        for _ in range(20):
            app.step(pygame.event.get())
        for recorder in (run.recorder, tutorial.recorder):  # don't leave empty sessions behind
            shutil.rmtree(recorder.dir, ignore_errors=True)
        assets.write_missing_report()
        pygame.quit()
        result.write_text(f"ok {now()}\n")
    except Exception:
        (OUTPUT_DIR / "smoke_test_error.txt").write_text(traceback.format_exc())
        raise


def run(args):
    from game.app import App
    app = App(args)
    if args.tutorial:
        from game.providers import make_provider
        from game.scenes.calibrate import CalibrateScene
        app.switch(CalibrateScene(app, make_provider("tutorial"), exit_when_done=True))
    app.run()


if __name__ == "__main__":
    args = parse()
    apply_overrides(args)
    if args.smoke_test:
        smoke_test(args)
    else:
        run(args)
