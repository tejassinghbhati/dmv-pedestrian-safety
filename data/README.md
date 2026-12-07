# Data dictionary for Topic 43

All records are synthetic. The generator uses the roll number **12413036** as its seed. A second stream derived from the seed and topic number supplies casualty counts. Reconciled records retain missing measurements. The model fits its imputer on training observations.

The CSV has one observation per intersection and calendar month, plus eight deliberately repeated rows. The nested JSON has one object per site. Six sites per plan in each of three zones yields 72 sites, each observed for 24 months. The January 2025 rollout gives the study a full year on each side.

| Field | Meaning |
| --- | --- |
| `site_id`, `month` | Composite observation key. Canonical site IDs run from J001 to J072. Months use YYYY-MM. |
| `reported_zone` | Zone recorded in the monthly source, including a small number of conflicts. |
| `crossings` | Estimated pedestrian crossings per site-month. A person may cross more than once. This is the exposure denominator for rates. |
| `speed_kmh`, `speed_copy` | Mean vehicle speed in km/h and redundant secondary reading with a small scale offset. The redundant field is excluded from the model. |
| `heavy_share` | Fraction of traffic consisting of heavy vehicles, between 0 and 1. |
| `uptime`, `review_days` | Fraction of scheduled system time online and enforcement review delay in days. Blank for comparison sites and before rollout. |
| `crashes` | Total crashes involving a pedestrian, including crashes of all severities. |
| `serious`, `fatal` | Mutually exclusive crash counts classified by worst pedestrian injury. |
| `deaths`, `serious_injuries` | People killed and people seriously injured. A single crash may injure multiple people or involve both a death and a serious injury. |
| `asset.id`, `asset.zone` | Canonical site key and zone in the JSON register. |
| `plan.arm`, `plan.start` | Comparison, red-light camera, speed camera or alcohol detection plan. Start month is blank for comparison sites. |
| `zone`, `arm`, `start`, `period`, `quarter` | Reconciled dimensions used to compare plans and aggregate time periods. |
| `crash_rate`, `speed_arm` | Crashes per 100,000 crossings and a derived flag used to illustrate categorical redundancy. |

Space and case variants of IDs are standardized. The register supplies the canonical zone. Speed values outside the simulation's 5–100 km/h plausibility range are marked missing. Monthly counts are generated from exposure, site risk, seasonal variation, a common year effect and an adjustment for intervention type and operating reliability. In rate tables, counts and exposure are summed before division. The primary comparative estimate averages annual changes across sites with equal site weights.
