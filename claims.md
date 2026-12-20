# What can be claimed

**Main finding.** At 0.14 m/s in the 2D model, all 54 profiles had more than 5% of the water on the wall at every tilt. All 162 slow runs were events. On new conditions both finalists had a zero median. No robust advantage of any shape on this metric.

**Acceptable second finding.** In 120 new pairs G46 had 51 events and R5 had 55. G46's fraction was lower in 17 pairs, equal in 98, higher in 5. This is a descriptive comparison on the main grid; the screening order changes at finer resolution.

**Also verified from data/runs.csv:** at 0.80 m/s, 0 events in 162 screening runs.

## Where the numbers come from

Run `python verify.py`. Fractions are multiplied by 100 only for display; rounding to the nearest hundredth of a percent. Ranking and threshold use unrounded values.

| Claim | Source and check |
|---|---|
| 6 references, 24 initial candidates, 2 rounds of 12, 3 parents per round | `profiles.csv`: profile, stage, parent. Lines Stage, Setup. |
| 54 × 12 = 648, then 120 × 2 = 240. Total 888 | `runs.csv`: profile, condition. Line Screen. Calibrations and repeats excluded. |
| 4 speeds 0.14–0.80 m/s, 3 tilts 0–30°, 3 mm inlet, control plane at 10 mm | `setup.json` and `runs.csv`: speed_m_s, tilt_deg. Line Setup. |
| 54 of 54 with events at every tilt at 0.14 m/s; 49 with all three fractions at 100% | `runs.csv`, S01–S03: fraction, event. Lines Events at minimum speed, Smallest speed. |
| Baseline spout at 15° on both grids: 100% at 0.14 m/s, 0% at 0.8 m/s | `gate.csv`: spacing_mm, attached, free. Lines Baseline. |
| Static angle set to 57°, measured 57.46° and 56.67° | `setup.json` static_angle_deg; `drop*.npy` x, y. Lines Drop. Calibration only. |
| G46: radius 0.632 mm, projection 3.5195 mm. R5: radius 0.4 mm, projection 1.1 mm | `profiles.csv`: radius_mm, projection_mm. Lines Finalist. |
| Screening: G46 2.62%, R5 18.06%, both 6 events of 12 | `runs.csv` S01–S12. Largest screening gap: 5.23% vs 36.12% at S06. |
| Validation medians both 0%. Difference 0 pp. Relative change undefined | `runs.csv` V001–V120. Lines Validation, Change. Division by zero is not replaced by 0% or 100%. |
| Validation mean 38.62% (G46) vs 41.66% (R5). Events 51 and 55 | Same lines and event. |
| 17 / 98 / 5 pairs from G46's side | `runs.csv`, matched by condition, sign of the fraction difference. Line Generated wins/ties/losses. |
| At 0.375 mm spacing the screening medians are 51.51% (R5) and 52.88% (G46) | `refined.csv`. Lines fine median. |
| 28 screening and 17 validation runs differ by more than 10 pp between window halves; 19 of 45 persist; no flag changes | `runs.csv` attached_bins, free_bins; `windows.csv`. Lines Window check, Extended. |
| Replays at 4 ms, 19 series of 81 frames | `replays/*.npz`. Lines Replay, Replays. |
| Time and CPU | `timing.csv`, `*_time.csv`: wall_s, cpu_s. Line Timing. |

The gap between screening medians must not be presented as an improvement percentage in independent validation. A zero median does not mean no dribbling. The comparison does not measure product performance, a particular glaze, or statistical significance.
