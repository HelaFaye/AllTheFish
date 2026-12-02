# HW-747 V0.0.2 — Phase A physical qualification

**State: NOT QUALIFIED.** This directory is a measurement procedure and an empty record template. No physical board measurement, IC identification, electrical limit, or pass result is asserted here.

## Controlled record

Start by copying [phase-a-record.template.json](phase-a-record.template.json) to a unit-specific record, for example:

```sh
cp hardware/qualification/hw-747-v0.0.2/phase-a/phase-a-record.template.json \
  hardware/qualification/hw-747-v0.0.2/phase-a/phase-a-record-unit-001.json
```

Keep the original template unchanged. Fill only the unit-specific copy. Preserve original, unannotated photos and raw instrument captures; create annotated copies rather than overwriting originals. Store evidence under a unit-specific `evidence/` directory and put relative paths plus SHA-256 hashes in the record. Do not commit private serial numbers or other identifying data unless appropriate for this repository.

The template enumerates **38 physical board pads** from the canonical inventory: 18 outer castellated pads (including 5V, GND and 3V3) and 20 underside solder pads (35 unique exposed GPIOs). It does not claim that the pad labels, copper routes or power-domain roles have been electrically confirmed. If the observed board differs, record the deviation; update `pinout.json` only after the physical evidence supports the correction.

Run the inventory/schema validator and regression tests:

```sh
python tools/validate_hw747_pinout.py
python tools/validate_hw747_phase_a.py
python -m unittest discover -s tools -p 'test_validate_hw747_phase_a.py' -v
```

The validator checks record structure, canonical pad coverage/identity, photo hashes and safe relative paths, unpowered continuity-test conditions, instrument/test-condition provenance, charger IC datasheet fields, power-tree path records, rail measurement completeness, reset-strap observation provenance and review prerequisites. A `QUALIFIED` status is rejected unless all required physical evidence sections are populated and an independent review is recorded as approved. The validator still cannot decide whether a measured connection is electrically correct, whether a datasheet applies to a marking, or whether a rail is safe; those remain engineering-review decisions.

## Safety and test order

1. **Identify the unit.** Photograph the front and back with USB-C orientation visible. Record observed PCB markings, board condition and any deviations from V0.0.2. Retain unmodified originals, annotate copies, and hash both.
2. **Make the board electrically inert before resistance/continuity work.** Disconnect USB, external supplies and the battery. Verify the board is discharged using an appropriate meter procedure before selecting resistance/continuity mode. Do not perform resistance/continuity tests on a powered board. Do not inject voltage into GPIOs.
3. **Build the continuity matrix from real endpoints.** Work through every row in `pad_inventory`. For each check, name both physical probe points (not just logical net names), the expected relationship and why that relationship is expected from a source or observed connection. Record the meter's raw display (including `OL`), numeric resistance when available, meter identity, test-condition ID, timestamp and evidence reference. Where the SoC-side endpoint or a trustworthy reference point is inaccessible, record `unresolved` / `not_accessible` with a reason. Do not mark a pad verified from its silkscreen or GPIO number alone. Avoid treating ESD-diode paths or semiconductor junction readings as direct copper continuity.
4. **Investigate the top-side BAT marking without bridging it.** Record its exact location and appearance. With all power disconnected, probe each accessible contact to physically identified reference points (including B+ and B−) and preserve the raw observations. Do not solder, bridge, scrape away mask, or use the BAT marking as a battery terminal. If the topology remains ambiguous, leave it unresolved.
5. **Identify the charger IC.** Photograph the package and transcribe every marking character exactly, including line breaks and orientation. Confirm the exact manufacturer and part number against an authoritative manufacturer datasheet. Record the datasheet revision/URL and inspect the surrounding programming components. A partial top code or board-family web page is not sufficient identification.
6. **Map the regulator and power paths.** Identify each relevant IC from its marking and datasheet. Draw an observed source/load diagram that distinguishes USB VBUS, board 5V, 3V3, battery terminals/charger path and any other rails. Mark every unverified edge as unknown; do not infer a path from a pad label or component proximity.
7. **Measure rails only after the input path and device limits are understood.** Record 5V, 3V3 and battery-domain observations with the exact power source, source current limit, board state, load identity/value, operating duration, measured voltage/current and component/board temperature. Begin with a conservative, current-limited setup consistent with the verified input path. Do not apply external power to an unidentified input or attach a load whose limit is unknown. A no-load reading is not a current-capability measurement. Do not exceed datasheet limits.
8. **Observe reset straps passively.** Record GPIO0, GPIO3, GPIO45 and GPIO46 during defined reset/boot events. Prefer high-impedance scope probes and retain waveforms; note probe capacitance/attenuation, trigger, timebase, reference ground and event sequence. Do not drive or externally bias strap pins to force a result. Include the GPIO0 BOOT-button state and EN/reset event.
9. **Review the evidence.** Resolve discrepancies against the exact physical unit, identify every instrument and test condition, retain negative/ambiguous results, and list remaining unknowns. Only an independent review may set a disposition; a structurally valid JSON record is not a physical pass.

## Record conventions

- The record uses schema version 2. All timestamps are ISO-8601 with a UTC offset; use UTC where possible.
- Each instrument record includes a stable `id`, type, manufacturer, model, serial number and calibration status. Record a calibration due date when applicable; use `unknown` rather than implying calibration status.
- Use a stable operator identity in `operator` and a separately identifiable reviewer in `review.reviewer`. The validator rejects a reviewed disposition when operator identity is missing or matches the reviewer after trimming and case-folding; this is a record-integrity guard, while actual independence still requires human process control.
- Each test-condition record includes a stable `id`, board power state, concise setup description and ambient temperature where available.
- `continuity_checks[].probe_points` must describe two distinct physical probe locations. Record the expected relationship and its source/physical basis. Each performed continuity check must reference at least one evidence file and a test condition whose board state is `unpowered_disconnected`. `raw_reading` is the meter display; `resistance_ohms` is numeric only when the meter gives a valid numeric resistance. `outcome` is an observation, not a pass/fail judgement. The optional `assessment` field is one of `matches_expectation`, `deviates_from_expectation` or `inconclusive`; it is required to claim qualification and cannot turn an `ambiguous` reading into a match.
- Use `unresolved` plus a reason rather than guessing. Preserve `open`, `ambiguous` and `not_accessible` results.
- For charger ICs, distinguish the literal package marking from the inferred manufacturer part number. Attach the authoritative datasheet reference.
- For rail readings, describe source and load state. Every entry records domain, source current limit where applicable, load, duration, raw and numeric voltage/current, temperature/location, instrument, powered test condition, timestamp and evidence file. `complete` requires all 5V, 3V3 and battery-domain entries.
- For reset straps, retain the waveform file and enough scope/probe configuration to reproduce the observation. Each observation records reset event, BOOT-button state, raw/numeric voltage, logic-level interpretation, instrument, powered test condition, probe configuration/loading note, timestamp and evidence.
- A `QUALIFIED` record requires every pad measured and assessed as matching its expected relation, measured BAT checks assessed against their expectations, an identified charger, fully mapped/verified power paths, all three rail domains, all four reset straps, hashed original front/back photos, no open findings and an approved independent review. This status is still a human engineering disposition; the validator checks record completeness, not the truth or safety of measurements.
- Keep raw evidence files unchanged. Record SHA-256 hashes for photographs and any captures used to support a conclusion.

## Required deliverables

- Orientation-annotated front/back images plus unmodified originals.
- A pad-by-pad record covering all 38 exposed pads; unresolved continuity endpoints remain explicit.
- BAT-marking observations with no bridging.
- Exact charger/regulator markings and authoritative datasheets.
- An observed source/load diagram.
- 5V, 3V3 and battery-domain rail observations with instrument, source/load, current and temperature context.
- GPIO0/3/45/46 reset-time observations and raw captures.
- A reviewed disposition and explicit list of unresolved items.

Phase A is not complete merely because the template validator passes. Phase B actual-board firmware startup and recovery remain separate gates; SPI slave runtime remains prohibited until Phase A and the required Phase B checks pass.
