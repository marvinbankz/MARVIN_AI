import sys

from marvin_app import run


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        from marvin_app import self_test

        raise SystemExit(self_test())
    run()
