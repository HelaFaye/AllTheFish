#!/bin/sh
# Mainboard routability study, fifth run (ROUTABILITY.md). Scratch output only: not a layout.
#
# usage: KROOT=/path/to/kicad-9.0.9-chroot FREEROUTING=/path/to/freerouting-1.9.0.jar \
#        hardware/sp2-board/mainboard/routing_study/route_study.sh [passes]
# KROOT is a root filesystem holding KiCad 9.0.9 (the CI image's), entered with chroot;
# /work inside it is the scratch directory. Freerouting runs on the host under xvfb-run.
# Freerouting's analytics hosts (api.segment.io) are not needed and should stay blocked.
HERE=$(cd "$(dirname "$0")" && pwd)
BOARD_DIR=$HERE/../..
MP=${1:-150}
W=$KROOT/work/route_study
mkdir -p $W
cp $BOARD_DIR/AllTheFish_SP2_Mainboard.kicad_pcb $W/in.kicad_pcb
cp $HERE/fanout.py $HERE/finish.py $W/
# Study rules: the project's net class with a 0.5/0.3 mm via (the board's minimum via).
python3 - $BOARD_DIR/AllTheFish_SP2_Mainboard.kicad_pro $W/study.kicad_pro <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["net_settings"]["classes"][0]["via_diameter"] = 0.5
json.dump(d, open(sys.argv[2], "w"), indent=2)
PY
run() { chroot $KROOT /usr/bin/env HOME=/root "$@"; }
# 1. U1 exposed-pad via array; 2. the nets Freerouting leaves open, routed first (pin 20's
# fan-out via site reserved); 3. a via beside every other GND/+3V3 pad, and 0.5 mm edge strips.
run python3 /work/route_study/fanout.py /work/route_study/in.kicad_pcb /work/route_study/s1.kicad_pcb ep
run env RESERVE=85.3,82.6 python3 /work/route_study/finish.py /work/route_study/s1.kicad_pcb /work/route_study/s2.kicad_pcb \
    VDD3P3:U1.3:C8.1 SP2_INT:U1.19:R6.2:10 CHIP_PU:U1.4:TP3.1 SD_D0:U1.39:R9.2
run python3 /work/route_study/fanout.py /work/route_study/s2.kicad_pcb /work/route_study/pre.kicad_pcb rest
cp $W/study.kicad_pro $W/pre.kicad_pro
# 4. Specctra round trip through Freerouting.
run python3 -c "import pcbnew; b=pcbnew.LoadBoard('/work/route_study/pre.kicad_pcb'); pcbnew.ExportSpecctraDSN(b,'/work/route_study/pre.dsn')" >/dev/null 2>&1
# KiCad 9 exports the DAUGHTERBOARD_EDGE_STRIP rule areas (pads/footprints only) as F.Cu wiring
# keepouts at x 85.2-86.9; tracks may cross the strip, so drop them.
python3 - $W/pre.dsn <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s, n = re.subn(r'\n\s*\(keepout "" \(polygon F\.Cu 0  85200 [^)]*\)\)', '', s)
open(p, "w").write(s); print("dropped strip keepouts", n)
PY
(cd $W && timeout 1800 xvfb-run -a java -jar $FREEROUTING -de pre.dsn -do pre.ses -mp $MP -mt 1 -dct 0 > fr.log 2>&1)
run python3 -c "
import pcbnew
b = pcbnew.LoadBoard('/work/route_study/pre.kicad_pcb'); pcbnew.ImportSpecctraSES(b, '/work/route_study/pre.ses')
pcbnew.SaveBoard('/work/route_study/routed.kicad_pcb', b)" >/dev/null 2>&1
run python3 -c "
import pcbnew
b = pcbnew.LoadBoard('/work/route_study/routed.kicad_pcb'); b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard('/work/route_study/routed.kicad_pcb', b)" >/dev/null 2>&1
cp $W/study.kicad_pro $W/routed.kicad_pro
run kicad-cli pcb drc --format json --severity-all -o /work/route_study/drc.json /work/route_study/routed.kicad_pcb >/dev/null 2>&1
python3 - $W/drc.json <<'PY'
import collections, json, re, sys
d = json.load(open(sys.argv[1])); nets = collections.Counter()
for x in d["unconnected_items"]:
    m = re.search(r"\[([^\]]+)\]", x["items"][0]["description"]); nets[m.group(1) if m else "?"] += 1
sig = {k: v for k, v in nets.items() if k not in ("GND", "+3V3")}
print("violations", dict(collections.Counter(v["type"] for v in d["violations"])),
      "| unrouted signal", sum(sig.values()), sig, "| plane", nets.get("GND", 0) + nets.get("+3V3", 0))
PY
