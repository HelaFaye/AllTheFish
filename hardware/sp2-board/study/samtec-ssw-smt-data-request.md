# Samtec SSW-SMT mechanical-data request checklist

**Status:** NOT SENT — prepare for an authorized owner/customer contact route.  
**Date prepared:** 2026-12-20  
**Selected connector:** Samtec SSW-104-22-F-D-VS-K-TR  
**Mating reference:** Amphenol 10129382-908002BLF right-angle male 2×4  
**Design authority:** preserve the owner-selected SD2SP2 Pro 2.0 footprint and copper unchanged.

## Purpose and boundary

Obtain exact MPN-specific mechanical information needed to progress the perpendicular daughterboard/mainboard assembly. This is a technical-information request, not a request for approval of the Pro land pattern, not a request to redesign it, and not a request to change the selected connector pair. No message has been sent and no account/customer credentials have been supplied.

The official [Samtec product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) exposes the exact variant and links to 3D model access through an email-gated flow. Use only an authorized customer/account or Samtec Customer Engineering Support route. The PSS lists CES@samtec.com for additional mechanical/product information; verify the current contact route before sending.

## Questions and requested data

1. **MPN-specific model:** Is there an authorized STEP/Parasolid/3D model for exact SSW-104-22-F-D-VS-K-TR? Please supply the permitted download or access route and identify the model revision.
2. **Functional datum definition:** Identify the datum references and endpoints used for insertion depth, socket aperture plane, housing/body height and SMT seating plane for this exact variant. State how the 0.145–0.250 in surface-mount catalog range is measured relative to the connector body and mating pin.
3. **Mating-pin envelope:** Provide any published min/max square-post cross-section, lead-in/chamfer, straightness, surface-finish or positional limits at the socket entrance. The comparison part is Amphenol 10129382-908002BLF, whose drawing Rev E calls out a 0.025 ±0.001 in square post and ⌀0.51 mm positional tolerance at MMC. This request is for underlying dimensional limits; it does not presume or request a land-pattern approval.
4. **Variant-specific alignment:** Are there SSW-SMT-specific linear and angular alignment/misalignment limits for this exact part and mating family? If so, provide their datum basis, test condition, whether compliance/float is assumed, and the applicable limits. The general PSS Rev B defaults its performance data to through-hole socket/terminal mating unless otherwise noted.
5. **Engagement and contact data:** Provide any exact-variant usable engagement range, minimum/maximum insertion and withdrawal force, contact normal force, contact resistance criteria and mating-cycle rating for the -F gold-flash contact finish. DigiKey's exact MPN listing reports 3.00 µin mating-contact gold; the catalog's 100-cycle figure is stated with 10 µin gold and is not assumed to apply to this selected 3.00 µin variant.
6. **Exact model orientation and optional polarization:** The public SSW series print already defines the -D double-row pin-numbering view on sheet 1 Figure 1 (-VS, double-row top view) and shows the optional -XX polarized-position feature on sheet 2 Figure 4. The selected MPN has no -XX code and its -K code is the Kapton pick-and-place pad, not a mechanical key. Please provide the exact MPN STEP/Parasolid coordinate-system orientation relative to that published numbering view, and confirm whether this selected configuration has any additional physical orientation/polarization feature.
7. **Mechanical support context:** Is there variant-specific mechanical guidance for perpendicular board-to-board use? General PSS §4.8 standoff text is not treated as a retention design for this orthogonal assembly.

## Public source basis

- [Samtec SSW surface-mount socket catalog](https://suddendocs.samtec.com/catalog_english/ssw_sm.pdf) — SMT insertion range, lead coplanarity and conditional cycle-life statement.
- [Samtec SSW/TSW Product Specification, Revision B](https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf) — §1.1 scope; §§4.1–4.2 alignment; §4.8 general standoff discussion; §5.1 customer engineering contact.
- [Samtec exact product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) — selected variant and authorized model-access path.
- [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf), sheet 1 Figure 1 (-VS, double-row top view) and sheet 2 Figure 4 — female pin numbering and optional -XX polarized-position feature.
- [DigiKey exact -TR MPN listing](https://www.digikey.com/en/products/detail/samtec-inc/SSW-104-22-F-D-VS-K-TR/7892510) — distributor attribute for 3.00 µin mating-contact gold thickness; not a cycle-life qualification.
- [Adom exact-MPN public CAD record](https://wiki.adom.inc/adom/ssw-104-22-f-d-vs-k-tr/files/README.md) — identifies 3D model origin as KiCad generic CAD and package-fit status as skipped; not exact Samtec vendor geometry.
- [Samtec SSW-DVS Rev A recommended PCB layout](https://suddendocs.samtec.com/prints/ssw-dvs.pdf) — published layout reference only; no request to change the selected Pro footprint/copper.
- [Amphenol 10129382 drawing, Revision E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf) — comparison post dimensions and component mating-length callout.

## Engineering disposition until data arrive

- Keep Pro outer J2's stock footprint ID, pad numbering, orientation and copper unchanged.
- Keep the mainboard connector footprint unplaced; the transform in common-mating-datum.json is grid/axis arithmetic, not a board placement.
- Do not interpret the conditional 0–1.957 mm datum-gap interval as a standoff or board gap.
- Keep cross-vendor mating acceptance, pin-row polarity, SSW-SMT fixed-board alignment, contact behavior, cycle life and physical engagement unverified.
- Develop an independent structural support/load path before the boards are treated as a mechanical interconnect. Do not use the connector solder lands as the sole retention system.
- After any response, record the exact source/answer revision and revise the simulator inputs/tests only when the evidence supports a measurable acceptance criterion.


## Public CAD access review — 2026-12-21

The public model routes were checked again for the exact selected female `SSW-104-22-F-D-VS-K-TR`:

- **Samtec official product page:** lists the exact `-TR` variant as a packaging option, but instant 3D model downloads require an email submission. No email, account or contact request was submitted.
- **DigiKey model page (ID 7892510):** names the exact `SSW-104-22-F-D-VS-K-TR` part but currently says “No models are currently available for this part” and offers guest account creation/login. No account was created, login attempted or download agreement accepted.
- **Ultra Librarian:** has an exact `SSW-104-22-F-D-VS-K-TR` page with STEP/IGES/STL model options, but the download prompt requires login/registration. The page could not be opened in this environment, so its model origin and exact geometry could not be inspected or accepted.
- **SnapMagic:** the accessible page is for the base `SSW-104-22-F-D-VS-K` part, not the exact `-TR` variant. It shows no 3D preview and offers a model request with a one-business-day turnaround; no model was requested or retrieved.
- **Adom exact-MPN record:** publishes an installable package with a STEP model identified as KiCad's generic `PinSocket_2x04_P2.54mm_Vertical_SMD` family. Its record explicitly marks package-fit validation as skipped because the drawing does not give body outline dimensions. It also says the datasheet has no pin numbers and the library assigns pins 1/2 by convention. This is useful provenance/context, not Samtec-native MPN-specific housing CAD or manufacturer pin-numbering authority.

No exact MPN-specific Samtec vendor STEP was obtained. The model-access checklist remains **NOT SENT**. No credential, personal email or account was supplied, and no message was sent to Samtec or a third party. Continue to keep the mainboard footprint unplaced and do not use the generic KiCad STEP for housing clearance, standoff, body fit, independent retention dimensions or pin-1/polarity decisions.
