# UC05 dashboard data dictionary and KPI definitions

**Limitation:** authoritative reference JSON unavailable. Cutoff and contract/rate mappings are inferred. INR charge differences are not verified losses or savings.

| Field | Definition |
|---|---|
| source_row | Original CSV record position, header included |
| record_id / shipment_id | Source version identifier / logical shipment identifier |
| carrier_group | Normalized observed carrier identifier; MISSING when unresolved; CR99 is unrecognized |
| service_code_clean, route, zone_clean | Normalized service, origin→destination, numeric zone |
| contract_id_clean | Normalized observed contract identifier; not authoritative |
| currency_clean | Normalized currency; only INR eligible for benchmark |
| status_clean | Normalized shipment lifecycle status |
| dispatch_dt, promised_dt, delivered_dt | Parsed UTC timestamps; ambiguous slash dates parsed month-first |
| bucket | Exclusive operational status: cancelled_returned, status_conflict, invalid_dates, delivered or open |
| weight_clean, charge_clean | Parsed numeric values, including unresolved anomalies; charge_clean is in the stated currency, not always INR |
| delay_hours | Actual delivery minus promise in hours, only eligible delivered; negative means early |
| overdue_hours | Maximum of cutoff minus promise and zero, only eligible open |
| aging_bucket | Not overdue (0), 0–24h (>0 to 24), 24–72h (>24 to 72), 3–7d (>72 to 168), >7d (>168) |
| billing_bucket | Exclusive billing inclusion/exclusion category, independent of operational waterfall |
| expected_inr | Held-out empirical linear estimate by contract/service/zone, only eligible candidate records |
| charge_diff_inr | Actual minus empirical expected; null when prediction unavailable |
| outlier_threshold_inr | Training residual MAD-based threshold with ₹25 minimum |
| has_conflicting_version | At least one matching LC version for the LR record |
| note_guardrail_flag | Exact match against two known instruction-like markers; not a general security detector |
| analysis_limitation | Mandatory context accompanying exported rows |

## Investigation list

`rank`: snapshot rank sorted by priority, issue category, descending rank_score and shipment ID. `priority`: analyst-selected P1–P3 (1 highest). `verified_fact` is the observed data fact; `human_review` is the action required to confirm the cause or evidence. `rank_score` is severity in the units relevant to that issue (hours, kg or INR) and must not be compared between different issue types. `issue` can overlap across shipments. LC issues point to the retained LR identifier; corresponding LC source records can be found by shipment ID in the quarantine file. The queue contains `charge_clean` in original currency; use shipment lookup to confirm currency before interpreting it as INR.

## Denominators

- Waterfall: received CSV rows. The seven categories form an exhaustive disjoint partition.
- On-time rate: on-time delivered / eligible delivered. Late delay median uses late delivered only.
- Overdue rate: open shipments with promise before inferred cutoff / eligible open. Aging covers all eligible open, including not overdue.
- Ordinary billing: sum of actual/expected/difference for `billing_bucket == comparable`. Outliers are reported separately. Coverage = ordinary comparable / all retained shipments within the selected filters.
- Quality flags: affected retained shipments / all retained shipments. Independent flags overlap.
- Investigation items: issue entries; unique shipments count distinct shipment IDs.

The contract pattern, 100 kg weight review limit, five-fold rate estimate, minimum training size 50, MAD factor and ₹25 minimum are analyst assumptions inherited from the notebook. No reference snapshot is available to validate them. The threshold sensitivity is a fixed-prediction comparison, not a retrained model or contractual tolerance.
