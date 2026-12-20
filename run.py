"""python run.py            sammelt neue Inserate und schreibt build/data.json
python run.py --offline  rechnet nur mit den gespeicherten Daten"""
import sys

from radar.pipeline import run

sys.stdout.reconfigure(encoding="utf-8")
run("build/state.sqlite", "build/data.json", fetch="--offline" not in sys.argv)
