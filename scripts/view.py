import sys

from robot_lab.cli import main

raise SystemExit(main(["view", *sys.argv[1:]]))
