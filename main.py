"""Consent Quest prototype.

    python main.py                                  # normal play
    python main.py --seed 42                        # reproducible option order
    python main.py --provider generated --rounds 6  # Calibrate preview: generated deals
"""
import argparse

from game.app import App


def parse(argv=None):
    p = argparse.ArgumentParser(description="Consent Quest prototype")
    p.add_argument("--provider", choices=["bank", "generated", "llm"], default="bank",
                   help="where Calibrate deals come from (llm currently falls back to bank)")
    p.add_argument("--rounds", type=int, default=None, help="number of Calibrate rounds (default 8)")
    p.add_argument("--seed", type=int, default=None, help="seed for option order (night choices, Calibrate)")
    return p.parse_args(argv)


if __name__ == "__main__":
    App(parse()).run()
