# Validation gate

The reference JSON is missing; all cutoff/rate conclusions are provisional. No verified savings claims.

## Verified in the authoring environment

- Ran `python -m src.reconcile --source <original CSV>` against the provided 200,000 records; all pipeline assertions and snapshot checks passed.
- Compared all 32 baseline metric fields with the refined notebook; exact counts/labels and float differences within 0.005.
- Ran seven automated tests in `tests/test_reconciliation.py`; see `test_results.txt`.
- Compiled `app.py` and `src` with `compileall`.
- Raw delivery-note column is excluded from all dashboard-facing row exports.
- New fixed-threshold sensitivity: 18,712 flags at ₹15; 7,886 at ₹25; 719 at ₹50; 620 at ₹75. These are not verified invoice errors.

## Version 2 UI acceptance checklist (pending browser verification)

Streamlit could not be installed in the authoring environment, so actual rendering, widget interactions and cloud deployment are not yet verified.

- [ ] Start app; verify four numbered sidebar screens appear and no exception is shown.
- [ ] Executive counts: 200,000 received, 190,000 retained, 159,353 eligible; waterfall totals 200,000.
- [ ] Delivered screen defaults to 141,112 eligible, 87,675 on time, 53,437 late, 62.13% on time.
- [ ] Select CR01, EXP, and H02 → H08; compare metrics with a filtered CSV. Try a combination with no matching records; rate should show N/A.
- [ ] Open tracker defaults to 18,241 overdue, including 17,325 over seven days; confirm oldest first and verify age-filtered downloads.
- [ ] Billing → Charge analysis defaults to 136,215 ordinary records and 7,886 outliers; net ordinary INR -38,387.98. Check carrier filtering and coverage.
- [ ] Billing → Investigation queue defaults to 109,853 issue entries across 97,534 shipments. Search an LR or SH ID; filter priority/issue, change pages and confirm full matching CSV download.
- [ ] Verify charts remain readable at normal laptop width, missing-reference warning is visible, and no delivery_note field is loaded or shown.
- [ ] Navigate away and back with filters selected; verify they persist. Use Reset to return to all records. Verify overview shortcuts and Previous/Next actions.
- [ ] Switch between Charge analysis and Investigation queue; verify shared shipment filters and independent queue search/priority/issue controls.
- [ ] Expand data quality, full comparison groups, coverage/sensitivity and downloads. Verify compact layout at laptop widths.
- [ ] Deploy only after local verification and publication permission review. Confirm cloud app metrics agree with local app.

## Human sign-off needed

Confirm date convention, authoritative cutoff, contract mapping and tariffs when reference becomes available. Confirm operational root causes separately. Review analytical assumptions and priorities with a human assessor.

## UI redesign verification

The new presentation layer preserves the original pipeline, view helpers, baseline and all processed data byte-for-byte. The original seven automated analytical tests passed again. The interface was compiled and the default screen bodies, filtered selections and empty views were exercised using a minimal Streamlit test double. This checks Python/plotting/export paths, not real widgets or browser layout. Streamlit installation remains unavailable in the authoring environment.
