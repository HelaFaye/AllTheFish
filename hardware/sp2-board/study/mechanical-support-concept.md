# Orthogonal-board mechanical support concept

**Status:** CONCEPT SCREEN ONLY — no dimensioned bracket, FEA, physical specimen, or retention qualification.  
**Selected study candidate:** mainboard-anchored, dielectric edge-capture bridge.  
**Connector/land authority:** retain the owner-selected Samtec SSW-104-22-F-D-VS-K-TR / Amphenol 10129382-908002BLF pair and Pro outer J2 lands unchanged.

## 1. Design intent

The 2×4 connector is the electrical interconnect, not the structural retention system. A separate support must carry insertion/extraction loads and board-bending moments from the daughterboard into the mainboard without relying on the female SMT solder joints, the male header tails, or the contact springs as the only load path.

The support must remain independently serviceable, avoid all contact/approach envelopes, avoid shorts, and not force an assumed connector datum or board gap before the selected MPN's functional datums and allowed engagement are known.

## 2. Constraints established from the current repository

- `AllTheFish_SP2_Daughterboard.kicad_pcb` declares 1.2 mm board thickness and a stepped, approximately 36.5 × 19.0 mm donor-derived outline. This is design metadata, not a physical specimen measurement.
- The board has **zero NPTH mounting holes**. Its eight through-hole pads are the 2×4 Amphenol connector pads. Those pads are not mounting points and must not be repurposed as fasteners.
- The mainboard is still schematic-only for this split-board architecture: no mainboard PCB, female footprint placement, support holes, or final assembly transform exists.
- The Samtec female's current STEP is KiCad's generic stock-model surrogate. The public exact-MPN record also uses generic KiCad geometry and marks package-fit verification as skipped. Neither establishes the actual housing envelope.
- Amphenol's official product page lists **no connector retention feature**. Rev E sheet 2 note 5's 2 lbf / 0.9 kg minimum is individual pin-to-housing retention before reflow; it is not a mating-pair withdrawal force or board-level retention rating. Independent structural support remains mandatory. Sources: [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html) and [Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf).
- Samtec SSW series print sheet 1 note 10 specifies **1.5 lbf minimum contact pushout force**. This is a female contact-to-insulator property; the reviewed note does not state direction or test condition and does not specify mated-pair withdrawal force or board-level retention. Do not combine the Amphenol and Samtec component-retention values into an assembly retention rating. Source: [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf).
- The mating gap, functional datum map, pin-row polarity and DOL-001 enclosure/arc clearance remain unresolved.

## 3. Preferred concept for the next CAD study: mainboard-anchored edge-capture bridge

Use a dielectric saddle/bridge secured to the mainboard by two mechanically separated fasteners, with a radiused channel or opposing bearing pads capturing a selected, non-electrical perimeter segment of the vertical daughterboard.

The intended load path is:

`daughterboard perimeter → broad capture faces → bridge body → two separated mainboard fasteners → mainboard`.

The bridge, not the connector, resists axial pull-out/push-in and the moment created by a load applied away from the support plane. The two anchor locations provide a reaction couple and reduce rotation about the connector axis. The bridge should use broad, radiused bearing faces to avoid point-loading or crushing the PCB edge. A non-conductive prototype is preferred until the final material and fastener clearances are selected.

Key features to preserve in the eventual parametric model:

1. **No daughterboard fastener holes in this first candidate.** Capture the board edge instead. This avoids changing the donor-derived insertion board or approaching the eight connector lands.
2. **Two spaced anchors on the mainboard.** Reserve locations only after the exact female housing, board outline, component keepouts and console shell are modelled.
3. **Adjustable datum/shim stack.** The support must not set a guessed board gap. Establish the connector's functional housing/aperture and seating-plane datums first, mate at the measured target engagement, then set the bridge shoulder/shims so the bracket does not preload or bottom the connector.
4. **Separated electrical and structural roles.** The support must not touch contacts, socket openings, solder fillets, male post tails, or the female land pattern. The connector lands remain unchanged.
5. **Captured edge is provisional.** Select the exact perimeter segment only after a complete board/connector/DOL-001 body-clearance model confirms that the capture faces do not obstruct insertion, removal, shell closure, service access, or nearby components.

This is the preferred *architecture to investigate*, not a released mechanical design. No support position, standoff length, screw size, material grade, edge pressure or board gap is specified here.

## 4. Alternatives and disposition

| Candidate | Disposition | Reason |
|---|---|---|
| Mainboard-anchored dielectric edge-capture bridge | **Preferred for CAD study** | Can provide an independent load path without adding holes to the current daughterboard; exact edge segment and mainboard anchors remain unplaced. |
| Paired L-brackets fastened through both PCBs | Reserve as fallback | Potentially stiff and serviceable, but requires new daughterboard holes and verified copper/console clearance. Do not add them before the edge-capture option is assessed. |
| Single central standoff or relying on connector solder joints | Reject as sole retention | A single support does not adequately resist the assembly moment; connector-only support leaves the SMT joints and contacts as structural elements. |
| Adhesive/tape as primary retention | Reject | Creep, aging, process control and serviceability are not established for the console environment. |

## 5. Parametric statics screen — equations only

For two support anchors separated by span (s), an ideal symmetric axial load (F) gives approximately (F/2) per anchor. A bending moment (M) about the connector line adds an opposing reaction couple of magnitude (M/s). A first-order two-anchor estimate is therefore:

`R_1 ≈ F/2 + M/s,   R_2 ≈ F/2 - M/s`.

This is only a rigid-body load-path equation. No numerical load, span, stress, factor of safety, deflection, fastener capacity or FEA result is claimed. The actual design loads must include measured connector insertion/extraction forces, board/assembly mass, handling and enclosure-installation loads. Samtec and Amphenol force data and the physical load case are not yet available.

Once geometry, material and loads are known, the bridge study should calculate bearing pressure at the daughterboard edge, fastener tension/shear, bracket bending, local PCB strain and worst-case datum displacement. FEA should then be correlated against a physical retention test; it cannot substitute for testing.

## 6. Gates before any dimensioned support or mainboard placement

1. Obtain the authorized exact-MPN Samtec STEP/Parasolid model plus documented SSW-SMT datum, alignment, engagement and force data. The request checklist is `samtec-ssw-smt-data-request.md` and remains **NOT SENT**.
2. Reconcile the Amphenol post datum, Samtec socket aperture/housing datum, SMT seating plane and board coordinate frames. Confirm physical pin-1/row polarity.
3. Acquire or establish an authoritative DOL-001 console/slot envelope and model the complete daughterboard, exact connector bodies, mainboard, and proposed bridge together.
4. Check whether a perimeter segment can be safely captured. If not, reassess paired L-brackets and explicitly account for any new holes/copper keepouts.
5. Obtain insertion/extraction and handling load cases; select support material/fasteners; build a dimensioned parametric model and run tolerance/statics/FEA studies.
6. Verify mating depth and contact behaviour on physical samples, then run a separate mechanical retention/deflection test.

Until these gates close, keep the mainboard footprint unplaced, do not freeze a support datum or gap, and make no fabrication or hardware-qualification claim.


## 7. Enclosure reference-source review — 2026-12-21

A public BitBuilt [GameCube Console Scan](https://bitbuilt.net/forums/threads/gamecube-console-scan.4136/) post lists meshes for the shell lid, top and bottom shells, and Serial/BBA covers (the GBA expansion port is explicitly absent). The post reports roughly 2.5 million triangles per mesh and warns that inaccessible-light regions may contain scan "blobs"; the meshes are provided as reference only. The post does not provide a DOL-001-specific dimensional-accuracy/scale statement or a license for the scan asset. It has **not** been downloaded, imported or redistributed, and it is not an accepted clearance datum.

A separate BitBuilt [DOL-001/DOL-101 rear-backplate model](https://bitbuilt.net/forums/threads/nintendo-gamecube-backplate-dol-001-dol-101.6857/) is explicitly marked CC0 1.0, but models the rear backplate rather than the underside SP2 bay/slot and therefore does not close this gate. Do not substitute either source for a measured bottom-shell/slot envelope. Continue to require a licensed/authorized or owner-supplied model with a documented scale/reference frame, local validation against physical datums, and physical fit review before using it for DOL-001/arc clearance or support placement.

