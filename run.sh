#!/bin/sh
# Translate config from stdin to XML file: ./run.sh -o out.xml < examples/physics_lab.conf
python3 "$(dirname "$0")/src/main.py" "$@"
