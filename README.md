# Pedestrian safety at urban intersections

**Data Mining and Visualization · Topic 43 · IIIT Sonepat**  
Tejas Singh Bhati · Roll No. 12413036 · DSA 2024–28  
Submitted to Dr. Mukesh Mann · Academic session 2026–27

[Open the project report (PDF)](Topic_43_Pedestrian_Safety.pdf)

How did crash and injury rates change after the January 2025 rollout of intelligent traffic management systems? This study follows 72 simulated intersections over 24 months and compares red-light cameras, speed cameras and alcohol detection with a comparison group. The estimated additional decline at rollout sites was 1.79 crashes per 100,000 pedestrian crossings (95% bootstrap interval for the signed contrast −2.66 to −0.89).

## Project materials

- [Analysis and data generator](road_safety.py)
- [Synthetic data](data/road_safety/) and [data dictionary](data/README.md)
- [Crash and injury rates](outputs/road_safety/arm_period_rates.csv), [dashboard](outputs/road_safety/dashboard.png) and [distribution plots](outputs/road_safety/distributions.png)
- [Full results](outputs/road_safety/results.json), [console output](outputs/road_safety/console.txt) and [all output tables](outputs/road_safety/)

## Reproduce the report

Run these commands from the repository root with Python 3.13.

```sh
python -m pip install -r requirements.txt
python road_safety.py
python src/build_report.py
```

The analysis uses roll number 12413036 as its random seed and regenerates the bundled data and output files. To rebuild only the PDF from the saved results, run the last command. The report includes the analytical code and console output in its appendices.

The assignment follows *Experiments for Data Analytics and Visualization*, Dr. Mukesh Mann, Section 13, Topic 43, printed page 52. The cover uses the [official IIIT Sonepat logo](https://iiitsonepat.ac.in/assets/logo-Vlr40RHh.png).
