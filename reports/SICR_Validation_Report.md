# RISKORA – SICR and Staging Validation Report

## 1. Executive Summary

The SICR and staging engine was implemented and tested on 24,351 accounts.
The independently calculated staging output was reconciled against the supplied Excel reference.
The observed stage match rate was 100.00%.

This reconciliation confirms agreement with the supplied workbook for this dataset. It does not, by itself, establish predictive performance or regulatory validation.

## 2. Stage Distribution

| Stage | Accounts | Portfolio Share |
|---|---:|---:|
| Stage 1 | 23,352 | 95.90% |
| Stage 2 | 994 | 4.08% |
| Stage 3 | 5 | 0.02% |

## 3. SICR Assessment

- Absolute SICR accounts: 286
- Relative SICR accounts: 0
- Combined SICR accounts: 286
- Low Credit Risk accounts: 14,519

The configured relative SICR threshold is 3.5. No eligible account exceeded this threshold under the selected Approach 3.

## 4. Excel Reconciliation

- Matching accounts: 24,351
- Mismatching accounts: 0
- Match rate: 100.00%

## 5. DPD Backstop Checks

- 30 DPD flagged accounts: 748
- 30 DPD accounts assigned Stage 2: 748
- 90 DPD flagged accounts: 5
- 90 DPD accounts assigned Stage 3: 5

## 6. Comparison of Three SICR Approaches

| Approach | Eligible Accounts | Relative SICR | Maximum Ratio | Mean Ratio |
|---|---:|---:|---:|---:|
| 1 | 9,676 | 0 | 2.6858 | 1.3973 |
| 2 | 9,832 | 0 | 2.7787 | 1.4098 |
| 3 | 9,832 | 0 | 2.3242 | 1.2173 |

## 7. Approach 3 Threshold Sensitivity

| Threshold | Relative SICR | Stage 1 | Stage 2 | Stage 3 |
|---:|---:|---:|---:|---:|
| 2.00 | 117 | 23,241 | 1,105 | 5 |
| 2.25 | 6 | 23,346 | 1,000 | 5 |
| 2.50 | 0 | 23,352 | 994 | 5 |
| 3.00 | 0 | 23,352 | 994 | 5 |
| 3.50 | 0 | 23,352 | 994 | 5 |
| 4.00 | 0 | 23,352 | 994 | 5 |

The threshold sensitivity analysis is diagnostic only. A production threshold should be supported by historical performance, risk appetite and documented model governance.

## 8. Interpretation and Limitations

- Excel reconciliation is implementation evidence, not independent model-performance evidence.
- Relative SICR is zero at the configured 3.5 threshold for the selected Approach 3.
- The supplied dataset does not currently provide an independent observed default outcome for Type I and Type II error measurement.
- Default-rate comparison, roll-rate validation, scenario sensitivity and out-of-time performance validation remain pending.
- The low-credit-risk flag does not override the DPD staging backstops in the implemented decision sequence.

## 9. Conclusion

The Python implementation reproduces the supplied workbook's staging classifications for all accounts in the current dataset. Further outcome-based and scenario-based validation is required before treating the framework as production-ready.

## 10. Generated Outputs

- `data/processed/sicr_decision_results.csv`
- `data/processed/sicr_validation_summary.csv`
- `reports/SICR_Validation_Summary.csv`
- `reports/SICR_Validation_Report.md`
