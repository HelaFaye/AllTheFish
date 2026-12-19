#!/usr/bin/env python3
"""Check the schematic's connectivity as KiCad sees it against the intended net table.

    kicad-cli sch export netlist --format kicadsexpr -o sch.net AllTheFish_SP2.kicad_sch
    hardware/sp2-board/schematic/check_schematic.py sch.net

nets.json (written by gen_schematic.py) holds every intended net and its physical/on-board pins.
Schematic-only ERC markers such as PWR_FLAG (on_board=no) remain in the schematic but are
intentionally absent from KiCad's exported board netlist. KiCad's netlist must have each
physical pin with exactly those pins, and no named net beyond them: a
label that missed its pin's end, or two nets joined by mistake, shows up here. (KiCad 7's
command line has no ERC; this is the connectivity part of one.)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def kicad_nets(path):
    t = open(path).read()
    nets = {}
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)', t, re.S):
        nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2))
        nets[m.group(1)] = sorted("%s.%s" % n for n in nodes)
    return nets


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: check_schematic.py NETLIST [EXPECTED_NETS_JSON]")
    got = kicad_nets(sys.argv[1])
    expected_path = sys.argv[2] if len(sys.argv) == 3 else os.path.join(HERE, "nets.json")
    want = json.load(open(expected_path))
    problems = []
    named = {k.lstrip("/"): v for k, v in got.items() if not k.startswith("unconnected-") and not k.startswith("Net-(")}
    for net, pins in want.items():
        if net not in named:
            problems.append("missing net %s %s" % (net, pins))
        elif named[net] != pins:
            problems.append("net %s: KiCad %s, wanted %s" % (net, named[net], pins))
    for net in named:
        if net not in want:
            problems.append("unexpected net %s %s" % (net, named[net]))
    stray = [k for k, v in got.items() if k.startswith("Net-(") and len(v) > 1]
    problems += ["unlabelled connection %s %s" % (k, got[k]) for k in stray]
    print("%d nets checked, %d pins" % (len(want), sum(len(v) for v in want.values())))
    print("\n".join("PROBLEM: " + p for p in problems) if problems else "connectivity matches the net table")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
