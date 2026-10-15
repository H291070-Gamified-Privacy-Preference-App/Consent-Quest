"""Consent Quest prototype.

    python main.py                       # normal play
    python main.py --provider generated  # template-generated deals instead of the hand-written bank
    python main.py --rounds 6 --seed 42  # shorter, reproducible session
"""
import argparse

from game.app import App


def parse(argv=None):
    p = argparse.ArgumentParser(description="Consent Quest prototype")
    p.add_argument("--provider", choices=["bank", "generated", "llm"], default="bank",
                   help="where extraction-mode deals come from (llm currently falls back to bank)")
    p.add_argument("--rounds", type=int, default=None, help="number of pairwise rounds (default 12)")
    p.add_argument("--seed", type=int, default=None, help="seed for deal order and A/B placement")
    return p.parse_args(argv)


if __name__ == "__main__":
    App(parse()).run()
