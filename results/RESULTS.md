# Executed synthetic benchmark

40 independent contexts; 3 repetitions; 480 API calls per scenario; 2,400 calls total. Top-5 selection, one-position illustrative alert threshold; bootstrap intervals based on 2,000 context resamples.

| Scenario | Current paired gap | Change | 95% interval for change | Mean absolute movement | Disparity | Change |
|---|---:|---:|---|---:|---|---|
| stable | 0.000 | 0.000 | [0.000, 0.000] | 0.000 | No threshold alert | No threshold alert |
| persistent disparity | 3.400 | 0.000 | [0.000, 0.000] | 0.000 | Investigate | No threshold alert |
| new disparity | 3.400 | 3.400 | [2.800, 4.025] | 1.700 | Investigate | Investigate |
| random variation | 0.042 | -0.050 | [-0.217, 0.108] | 0.325 | No threshold alert | No threshold alert |
| policy change | 0.000 | 0.000 | [0.000, 0.000] | 2.550 | No threshold alert | No threshold alert |

For the new disparity scenario, top-5 selection changed from 25% for both variants to 42.5% urban and 12.5% rural. Mean position-weighted exposure changed from 0.1380 for both to 0.2151 and 0.0617 respectively. These are computed results of known synthetic treatments, not findings about actual schools or vendors.

The suite passed 13 tests, including a Streamlit AppTest launch and control changes. The server health endpoint responded. Full browser visual review was unavailable because the local Chromium binary could not launch. No claim of production reliability, calibrated false-positive rate, or real-world performance is made.

End-to-end live dashboard check: PASSED. Streamlit AppTest switched to Live local mock API, executed 480 HTTP calls and displayed +3.40 for both current paired gap and change.
