#!/usr/bin/env python3
"""Deterministic analytical screen for the selected SP2 connector pair.

This is a conditional dimensional screen, not a contact-mechanics solver or
cross-vendor qualification. The mainboard remains unplaced.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_INPUT = HERE / "mating-interface-tolerance.json"
DEFAULT_DATUM = HERE / "common-mating-datum.json"


def interval_from_nominal(nominal: float, tolerance: float) -> list[float]:
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    return [round(nominal - tolerance, 9), round(nominal + tolerance, 9)]


def evaluate_depth(length_interval: list[float], samtec_interval: list[float], datum_gap: float) -> dict[str, Any]:
    """Check whether the entire effective insertion interval lies in the SSW window."""
    if datum_gap < 0:
        raise ValueError("datum gap must be non-negative")
    effective = [round(length_interval[0] - datum_gap, 9), round(length_interval[1] - datum_gap, 9)]
    lower_margin = round(effective[0] - samtec_interval[0], 9)
    upper_margin = round(samtec_interval[1] - effective[1], 9)
    within = lower_margin >= -1e-9 and upper_margin >= -1e-9
    return {
        "datum_gap_g_mm": round(datum_gap, 9),
        "effective_insertion_depth_interval_mm": effective,
        "margin_to_samtec_minimum_mm": lower_margin,
        "margin_to_samtec_maximum_mm": upper_margin,
        "interval_inside_samtec_window": within,
        "disposition": "CONDITIONAL_INTERVAL_OVERLAP" if within else "OUTSIDE_INTERVAL_AT_WORST_CASE",
    }


def evaluate_grid(datum: dict[str, Any]) -> dict[str, Any]:
    """Reapply the candidate axis transform and compare same-numbered centres."""
    male = datum["male_header"]
    female = datum["female_socket"]
    transform = datum["provisional_mainboard_footprint_transform"]
    ox, oy, oz = [float(v) for v in transform["candidate_origin_common_frame_mm"]]
    male_by_pin: dict[int, list[float]] = {}
    origin_x = float(male["footprint_origin_mm"][0])
    offset_y = float(male["model_transform"]["offset_xyz_mm"][1])
    for row in male["step_tail_to_mating_post_row_map"]:
        pin = int(row["pin"])
        tail_y = float(row["tail_centre_model_mm"][1])
        # KiCad: rotate the model 180 deg about Z, add the Y-up model offset, negate Y into the
        # Y-down footprint frame, then the +90 deg footprint rotation maps footprint y to board x.
        footprint_y = -(-tail_y + offset_y)
        x = origin_x + footprint_y
        y = float(male["transformed_post_tip_grid"]["y_tip_plane_board_mm"])
        z = float(row["board_z_row_mm"])
        male_by_pin[pin] = [x, y, z]

    female_by_pin: dict[int, list[float]] = {}
    for point in female["mating_aperture_grid"]["centres_in_model_frame_mm"]:
        pin = int(point["pin"])
        model_x, model_y, model_z = [float(v) for v in point["xyz"]]
        # Candidate right-handed map: model X -> common +Z; Y -> common +X; Z -> common +Y.
        female_by_pin[pin] = [ox + model_y, oy + model_z, oz + model_x]

    expected = set(range(1, 9))
    if set(male_by_pin) != expected or set(female_by_pin) != expected:
        raise ValueError("expected eight same-numbered connector positions")

    residuals = []
    for pin in range(1, 9):
        m, f = male_by_pin[pin], female_by_pin[pin]
        delta = [round(f[i] - m[i], 9) for i in range(3)]
        radial = round((delta[0] ** 2 + delta[2] ** 2) ** 0.5, 9)
        residuals.append({"pin": pin, "delta_xyz_mm": delta, "radial_grid_residual_mm": radial})

    max_radial = max(item["radial_grid_residual_mm"] for item in residuals)
    axial_separations = [item["delta_xyz_mm"][1] for item in residuals]
    expected_separation = float(transform["separation_mm"])
    max_axial_error = max(abs(value - expected_separation) for value in axial_separations)
    return {
        "status": "CANDIDATE_GRID_TRANSFORM_CHECK_ONLY",
        "female_model_provenance": female["mating_aperture_grid"]["source_model"],
        "point_count": len(residuals),
        "per_pin_residuals": residuals,
        "maximum_radial_grid_residual_mm": max_radial,
        "nominal_axial_plane_separation_mm": expected_separation,
        "maximum_axial_separation_error_mm": round(max_axial_error, 9),
        "numerical_grid_alignment": max_radial <= 1e-6 and max_axial_error <= 1e-6,
        "physical_pin_row_orientation": "NOT_CONFIRMED",
        "mainboard_footprint_placed": False,
    }


def build_report(input_path: Path = DEFAULT_INPUT, datum_path: Path = DEFAULT_DATUM) -> dict[str, Any]:
    spec = json.loads(input_path.read_text(encoding="utf-8"))
    datum = json.loads(datum_path.read_text(encoding="utf-8"))
    inch_to_mm = float(spec["inputs"]["inch_to_mm"])
    post = spec["inputs"]["amphenol_post_square_in"]
    post_mm = interval_from_nominal(float(post["nominal"]) * inch_to_mm, float(post["tolerance_plus_minus"]) * inch_to_mm)
    length = spec["inputs"]["amphenol_mating_length_mm"]
    mating_mm = interval_from_nominal(float(length["nominal"]), float(length["tolerance_plus_minus"]))
    insertion = spec["inputs"]["samtec_ssw_insertion_depth_in"]
    samtec_mm = [round(float(insertion["minimum"]) * inch_to_mm, 9), round(float(insertion["maximum"]) * inch_to_mm, 9)]
    scenarios = [evaluate_depth(mating_mm, samtec_mm, float(g)) for g in spec["datum_gap_scenarios_mm"]]

    # Require all mating-length extremes to stay inside the SSW insertion window.
    gap_min = max(0.0, mating_mm[1] - samtec_mm[1])
    gap_max = mating_mm[0] - samtec_mm[0]
    allowable_gap = [round(gap_min, 9), round(gap_max, 9)] if gap_max >= gap_min else None

    return {
        "schema_version": 1,
        "status": "ANALYTICAL_TOLERANCE_SCREEN_NOT_CROSS_VENDOR_QUALIFICATION",
        "selected_pair": spec["selected_pair"],
        "source_revisions": spec["sources"],
        "part_specific_provenance": {
            "selected_mating_contact_finish_thickness_microinch": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cycles_rating"]["selected_variant_gold_thickness_microinch"],
            "selected_mating_contact_finish_thickness_source": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cycles_rating"]["selected_variant_gold_thickness_source"],
            "selected_variant_cycle_life": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cycles_rating"]["selected_variant_cycle_life"],
            "public_cad_record": {
                "source_url": spec["sources"]["adom_public_cad_record"]["url"],
                "reported_model_origin": spec["inputs"]["assembly"]["public_cad_record_origin"],
                "package_fit_validation": spec["inputs"]["assembly"]["public_cad_package_fit"],
                "exact_mpn_vendor_step_available": spec["inputs"]["assembly"]["exact_mpn_vendor_step_available"],
            },
        },
        "calculated_intervals": {
            "amphenol_post_square_width_mm": post_mm,
            "samtec_nominal_square_post_mm": round(float(spec["inputs"]["samtec_nominal_square_post_in"]) * inch_to_mm, 9),
            "amphenol_post_true_position_diameter_mm": spec["inputs"]["amphenol_post_true_position_diameter_mm"],
            "post_size_fit": "UNKNOWN_NO_PUBLISHED_SAMTEC_ACCEPTANCE_INTERVAL_FOR_THIS_CROSS_VENDOR_POST",
            "amphenol_mating_length_mm": mating_mm,
            "samtec_ssw_insertion_depth_mm": samtec_mm,
            "conditional_datum_gap_interval_mm": allowable_gap,
            "conditional_datum_gap_note": "Mathematical interval only. Not an approved board gap or stand-off. Validity depends on reconciling the Amphenol DIM-F and Samtec insertion-depth functional datums.",
        },
        "datum_gap_scenarios": scenarios,
        "alignment_and_retention": {
            "samtec_initial_alignment_allowance_mm_each_axis": spec["inputs"]["alignment"]["initial_allowance_mm_each_axis"],
            "samtec_final_alignment_allowance_mm_each_axis": spec["inputs"]["alignment"]["final_allowance_mm_each_axis"],
            "samtec_alignment_condition": spec["inputs"]["alignment"]["condition"],
            "samtec_alignment_pSS_scope": spec["inputs"]["alignment"]["published_scope"],
            "samtec_alignment_selected_ssw_application": spec["inputs"]["alignment"]["selected_ssw_application"],
            "samtec_alignment_use_classification": spec["inputs"]["alignment"]["use_classification"],
            "samtec_angular_alignment_sections": spec["inputs"]["alignment"]["angular_alignment"]["sections"],
            "samtec_angular_alignment_scope": spec["inputs"]["alignment"]["angular_alignment"]["published_scope"],
            "samtec_angular_alignment_use_classification": spec["inputs"]["alignment"]["angular_alignment"]["use_classification"],
            "current_interface_float_provided": spec["inputs"]["assembly"]["interface_float_provided"],
            "alignment_disposition": "NOT_DEMONSTRATED_FOR_CURRENT_FIXED_BOARD_CONCEPT",
            "samtec_surface_mount_catalog": {
                "application_scope": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["application_scope"],
                "maximum_smt_lead_coplanarity_mm": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["maximum_smt_lead_coplanarity_mm"],
                "insertion_depth_interval_mm": samtec_mm,
                "cross_vendor_mating": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cross_vendor_mating"],
                "published_cycles": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cycles_rating"]["published_max_cycles"],
                "cycles_gold_thickness_microinch": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cycles_rating"]["gold_thickness_microinch"],
                "selected_variant_cycle_life": spec["inputs"]["samtec_ssw_surface_mount_catalog"]["cycles_rating"]["selected_variant_cycle_life"],
            },
            "amphenol_retention_feature": "NONE_PER_SELECTED_PART_PRODUCT_DATA",
            "connector_component_retention": spec["inputs"]["component_retention"],
            "mating_pair_withdrawal_force": spec["inputs"]["component_retention"]["mating_pair_withdrawal_force"],
            "board_level_retention_rating": spec["inputs"]["component_retention"]["board_level_retention_rating"],
            "retention_disposition": "OPEN_INDEPENDENT_SUPPORT_REQUIRED",
            "independent_retention_designed": spec["inputs"]["assembly"]["independent_retention_designed"],
            "mechanical_support": {
                "samtec_pss_section": spec["inputs"]["mechanical_support"]["samtec_pss_section"],
                "published_context": spec["inputs"]["mechanical_support"]["published_context"],
                "orthogonal_assembly_applicability": spec["inputs"]["mechanical_support"]["orthogonal_assembly_applicability"],
                "current_strategy": spec["inputs"]["mechanical_support"]["current_strategy"],
                "independent_retention_designed": spec["inputs"]["mechanical_support"]["independent_retention_designed"],
            },
            "cycle_life_disposition": "NOT_ESTABLISHED_FOR_SELECTED_SSW_-F_GOLD_FLASH_VARIANT",
        },
        "grid_transform_check": evaluate_grid(datum),
        "limitations": [
            "The Samtec insertion-depth window is a family-level mechanical specification; it is an analytical screen, not evidence that Samtec accepts this Amphenol cross-vendor post.",
            "Amphenol DIM F and Samtec insertion-depth datums have not been shown to be coincident; datum gap g is unresolved.",
            "The Amphenol square-post width interval is known, but Samtec's accepted cross-vendor socket-entry tolerance interval is not published in the reviewed material.",
            "Samtec SSW/TSW PSS Revision B defaults its performance data to a through-hole mated configuration. Its 4.1.1/4.1.2 alignment figures are therefore not treated as SSW surface-mount acceptance limits; applicability to the selected SSW-SMT variant requires variant-specific confirmation.",
            "The PSS alignment figures also describe applications where at least one interface half can float. No float mechanism is present in the current concept, but no exact SSW-SMT requirement is inferred from the generic through-hole-scoped PSS.",
            "Samtec PSS §§4.2.1–4.2.2 angular alignment content shares the PSS §1.1 through-hole default; it is not used as an SSW-SMT angular acceptance limit.",
            "Samtec PSS §4.8 gives general board-to-board standoff guidance; it does not define a support geometry or load path for this perpendicular board assembly.",
            "The SSW surface-mount catalog's 100-cycle qualification is associated with 10 microinch gold, not the selected -F gold-flash contact option; selected-variant cycle life remains unestablished.",
            "The reviewed SSW surface-mount catalog does not document cross-vendor mating acceptance for the Amphenol 10129382 post.",
            "The female STEP used for the grid check is generic KiCad stock geometry, not exact MPN-specific Samtec CAD; no body-collision or board-plane stack simulation is claimed.",
            "Amphenol specifies no retention feature for this header; the board assembly needs an independent load path and retention design.",
            "No physical mounted orientation, mating force, contact resistance, cycle life, console fit, fabrication, electrical or hardware qualification is implied.",
        ],
        "next_design_actions": [
            "Obtain exact MPN-specific Samtec CAD through an authorized route, then reconcile housing/aperture datums to the Samtec drawing and Amphenol DIM F.",
            "Request the exact MPN-specific model and published SSW-SMT linear/angular alignment, engagement, post-envelope and selected -F contact-life data through Samtec's authorized customer-support route; do not request a land-pattern change or written approval of the owner-selected Pro lands.",
            "Resolve the connector's functional housing/aperture datums and decide on a supported fixed-datum tolerance stack or engineered compliance only after applicable variant-specific limits are known.",
            "Design an independent mechanical load path and retention strategy for the orthogonal boards; PSS §4.8 generic board-to-board standoff guidance is not a finished design for this assembly.",
            "Only after datum, float/position and physical row orientation are resolved, advance the candidate transform to a provisional mainboard PCB placement and full-body collision/console-envelope simulation.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--datum", type=Path, default=DEFAULT_DATUM)
    parser.add_argument("--output", type=Path, help="Optional JSON report output path.")
    args = parser.parse_args()
    encoded = json.dumps(build_report(args.input, args.datum), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
