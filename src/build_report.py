"""Rebuild this project's PDF from its saved results, figures and analytical code."""
import json
import textwrap

import pandas as pd

from course_methods import ROOT
from report_layout import Report, WIDTH, fonts, source_listings

TITLE = "Topic 43. Pedestrian safety at urban intersections"
PDF = ROOT / "Topic_43_Pedestrian_Safety.pdf"
OUTPUT = ROOT / "outputs" / "road_safety"


def table_data(name):
    return pd.read_csv(OUTPUT / (name + ".csv"))


def num(value, digits=2):
    return f"{value:,.{digits}f}"


def prob(value):
    return f"{value:.3g}"


def study_report(r, m):
    r.page(TITLE)
    r.para("The manual asks how intelligent traffic management systems (ITMS) affect pedestrian "
           "crashes, fatalities and serious injuries, where risk remains high, and what prevents "
           "equipment deployment from translating into reliable operation.")
    r.heading("Study design")
    r.para("The simulated city contains 72 intersections in three zones. Each zone contributes six "
           "sites to each of four plans. The plans are red-light cameras, speed cameras, alcohol "
           "detection and continued comparison. The study covers the entire generated population "
           "from January 2024 to December 2025. All three interventions start in January 2025. "
           "Balanced coverage by zone is the simulated allocation rule.")
    r.para("The CSV contains monthly crossing estimates and crash counts. Nested JSON stores site "
           "identity, zone, intervention and start month. Site risk, crossing volume and season vary. "
           "The generator gives every site a common second-year decline. It gives active sites a "
           "further reduction that varies with system uptime and enforcement review delay.")
    r.heading("Primary outcome and hypotheses")
    r.para("At each site, sum the year’s pedestrian crashes, divide by total pedestrian crossings "
           "and multiply by 100,000. Subtract the 2024 rate from the 2025 rate. The primary contrast "
           "is the mean change across the three active arms minus the mean change at comparison "
           "sites. Each site has equal weight in this contrast.")
    r.para("The null hypothesis for one-way ANOVA is equal mean site-level change across all four "
           "arms. A 95% percentile interval uses 3,000 bootstrap draws of whole sites within arm. "
           "The plans have 18 sites each. Severity counts classify crashes by worst injury and are "
           "mutually exclusive. Separate casualty fields allow more than one injured or killed "
           "pedestrian in a single crash.")

    r.heading("Crash and injury rates")
    tab = table_data("arm_period_rates").set_index(["arm", "period"])
    arms = ["Comparison", "Red-light", "Speed", "Alcohol"]
    rows = []
    for arm in arms:
        a, b = tab.loc[(arm, "Before")], tab.loc[(arm, "After")]
        rows.append([arm, f"{a.crashes_rate:.2f} → {b.crashes_rate:.2f}",
                     f"{a.serious_rate:.2f} → {b.serious_rate:.2f}",
                     f"{a.fatal_rate:.2f} → {b.fatal_rate:.2f}"])
    r.para(f"The panel records {m['crashes']:,} simulated pedestrian crashes across "
           f"{m['crossings']:,} crossings. Of those crashes, {m['serious']:,} were classified "
           f"as serious and {m['fatal']:,} as fatal. The table pools crossings within each arm.")
    r.table(["Deployment plan", "All crashes", "Serious crashes", "Fatal crashes"], rows,
            [122, 122, 126, WIDTH-370])
    r.para("Rates per 100,000 pedestrian crossings. Each pair reads from 2024 to 2025. "
           "The comparison arm also improved, making its change important to the interpretation.", 9.5)
    cases = tab.reset_index()
    active = cases[cases.arm != "Comparison"].groupby("period").sum(numeric_only=True)
    comp = tab.loc["Comparison"]
    def pairs(frame, key):
        rate = 100000*frame[key]/frame.crossings
        return f"{rate['Before']:.2f} to {rate['After']:.2f}"
    r.heading("Change relative to comparison sites")
    r.para(f"The site-weighted contrast was {m['contrast']:.2f} crashes per 100,000 crossings "
           f"(95% bootstrap interval {m['ci'][0]:.2f} to {m['ci'][1]:.2f}). "
           f"The omnibus test gave F(3, 68) = {m['anova_f']:.2f}, p = {prob(m['anova_p'])}. "
           "This supports a difference somewhere among the four simulated arms. Individual "
           "pairwise effects would require their own comparisons.")
    r.page("ITMS dashboard")
    r.figure(OUTPUT / "dashboard.png")
    r.caption("Figure 1. The dashed line marks the January 2025 rollout. Quarterly and severity rates "
           "pool exposure before division. The location ranking uses the full post-rollout year. "
           "Uptime is defined only for active equipment.")
    r.para(f"At rollout sites, pedestrian deaths per 100,000 crossings changed from "
           f"{pairs(active, 'deaths')} and serious injuries from {pairs(active, 'serious_injuries')}. "
           f"Comparison-site rates changed from {pairs(comp, 'deaths')} for deaths and "
           f"{pairs(comp, 'serious_injuries')} for serious injuries.")
    r.para(f"In {m['low_uptime']} of {m['active_months']} active site-months, equipment was online "
           f"for less than 80% of scheduled time. Review took over four days in {m['long_review']} "
           "site-months. In a field pilot, record outage reasons and time to review beside exposure "
           "and severity. Prioritize sustained high rates, then check whether an equipment or "
           "process change improved uptime and subsequent safety outcomes.")

    hot = table_data("site_changes").head(3)
    r.heading("Sites for follow-up")
    r.table(["Site", "Zone", "Plan", "2024 rate", "2025 rate"], [
            [s.site_id, s.zone, s.arm, num(s.Before), num(s.After)] for s in hot.itertuples()],
            [66, 99, 116, 106, WIDTH-387])
    r.para("J005 had the highest remaining rate although its rate fell. J057 had both a high "
           "remaining rate and an increase. Review treatment eligibility at the comparison site "
           "and check device coverage and "
           "review delays at the equipped site.")

    r.page("Crash-rate distributions and data quality")
    r.figure(OUTPUT / "distributions.png")
    r.caption("Figure 2. Each observation is one intersection’s 2025 rate minus its 2024 rate. "
           "Values below zero indicate fewer crashes per crossing. The cumulative curves show "
           "the fraction of sites at or below each change. The boxes show quartiles and the "
           "violins show smoothed distributions for 18 sites per arm.")
    r.para(f"Across 72 sites, baseline mean speed had a weak association with baseline crash rate "
           f"(Pearson r = {m['corr']:.2f}, p = {prob(m['corr_p'])}). A single site or a single "
           "speed reading gives little basis for ranking risk. In observed data, changing pedestrian "
           "routes, altered reporting and treatment selection would also affect the comparison. "
           "The generator embeds an intervention effect, so the exercise cannot establish "
           "effectiveness in an actual city.")


def techniques(r, m):
    primary = "speed (km/h)"
    model = m["model"]
    r.heading("Source reconciliation")
    r.para("Start with 1,736 CSV rows. Eight are exact duplicates. Canonical site IDs link "
           "all 1,728 remaining site-months to the JSON register. The register resolves 15 zone "
           "conflicts. There are 65 originally missing speed values and seven implausible "
           "readings above 100 km/h under the simulation’s range rule. Heavy-vehicle share "
           "is missing in 65 rows. Uptime and review delay apply only after deployment.")
    r.heading("Missing values, noise and redundant measurements")
    r.para(f"In training data, the absolute Z-score rule (>3) flagged {model['zflag']} valid "
           f"{primary} readings. Tukey’s 1.5-IQR fences flagged {model['iqrflag']}. "
           "Plausible extremes were retained. An exported smoothing example replaces observations "
           "with the median of their training quintile. That transformation is diagnostic. "
           "The regression uses the original feature after imputation.")
    association = "deployment arm versus its derived speed-plan flag"
    decision = "The derived flag repeats plan information."
    r.para(f"The chi-square redundancy check for {association} gave "
           f"χ²({model['chi_df']}) = {model['chi']:.2f}, p = {prob(model['chi_p'])}. "
           f"{decision} This exploratory feature audit uses training rows.")

    r.page("Traffic data reduction and model validation")
    r.heading("Imputation accuracy")
    r.para("The audit masks about 10% of observed training cells and measures reconstruction "
           f"error in original units. The table shows {primary}. Predictive models use median "
           "imputation as a fixed, reproducible baseline. The duplicate measurement was excluded "
           f"from model inputs (training Pearson r = {model['duplicate_r']:.3f}).")
    comp = table_data("imputation_comparison")
    part = comp[comp.variable.eq(model["feature"])]
    r.table(["Training-mask reconstruction", "Masked values", "Mean absolute error"], [
            [v.method, v.masked_cells, num(v.MAE, 3)] for v in part.itertuples()],
            [224, 106, WIDTH-330])
    r.heading("Held-out prediction")
    desc = "speed, heavy-vehicle share and pedestrian crossings"
    output = "crashes per 100,000 crossings"
    r.para(f"The regression predicts {output} from {desc}. Whole "
           f"sites were allocated as groups, with {model['train_groups']} for training "
           f"({model['train']} rows) and {model['test_groups']} for testing ({model['test']} rows). "
           "The scikit-learn pipeline fits median imputation and median/IQR scaling on training "
           "rows, then fits ordinary least squares. Held-out targets enter only the evaluation.")
    r.table(["Validation measure", "Result"], [
        ["Model mean absolute error", f"{model['mae']:.2f} {output}"],
        ["Training-median baseline error", f"{model['baseline']:.2f} {output}"],
        ["Held-out R²", num(model["r2"], 3)],
        ["Principal components 1 and 2", " + ".join(f"{100*v:.1f}%" for v in model["variance"])
                                          +" of variance"],
        ["Equal-fraction stratified training sample", f"{model['sample']} rows"],
        ["Supervised tree cut points for "+primary, ", ".join(num(v, 1) for v in model["thresholds"])]
    ], [258, WIDTH-258])
    r.para("The traffic model offers little forecasting value on unseen intersections. Its negative "
           "R² places squared error above the held-out-mean benchmark, even though absolute error "
           "is slightly lower than the training-median baseline.")
    r.heading("Data reduction")
    centers = table_data("cluster_centroids")
    r.para(f"Two-component PCA retains {100*sum(model['variance']):.1f}% of training variance. "
           f"Three k-means centroids summarize the training rows. Their {primary} ranges from "
           f"{centers[model['feature']].min():.1f} to {centers[model['feature']].max():.1f}. "
           "The linear model compresses the predictor–outcome relationship into a fitted equation. "
           "The stratified extract retains about one quarter of each training stratum. The tree "
           "learns one-variable intervals by minimizing squared error against the training outcome.")
    r.heading("OLAP analysis")
    roll = table_data("cube_roll_up").set_index("zone").loc["Central", "measure"]
    r.para(f"The Central-zone roll-up gives {roll:.2f} crashes per 100,000 crossings. Drill-down "
            "adds period and arm. Slice selects the after period. Dice selects after-period speed "
            "and red-light sites. Pivot lays out period by zone. Each displayed rate divides "
            "summed crashes by summed crossings before scaling.")


def contents(r, m):
    # At this point the study starts on physical page 3, after the cover and contents.
    sections = []
    for number, (title, _) in enumerate(r.pages, start=3):
        sections.append((title, number))
        if title == "Appendix B. Python source code":
            break
    r.page("Contents", first=True)
    r.table(["Section", "Page"], sections, [WIDTH-48, 48],
            destinations=[number for _, number in sections])
    r.heading("Study summary")
    r.para(f"At {m['sites']} simulated intersections, the crash rate fell by an additional "
           f"{abs(m['contrast']):.2f} crashes per 100,000 pedestrian crossings at rollout sites "
           f"relative to comparison sites (95% bootstrap interval for the signed contrast "
           f"{m['ci'][0]:.2f} to {m['ci'][1]:.2f}). The estimate gives each intersection equal weight.")
    r.heading("Sources and project files")
    r.para("Dr. Mukesh Mann’s Experiments for Data Analytics and Visualization, Section 13, "
           "printed pages 43–52, gives the assignment requirements. Topic 43 appears on "
           "printed page 52. The cover uses the official IIIT Sonepat emblem. The data were "
           "generated for this assignment using roll number 12413036 as the random seed.")
    r.table(["Repository path", "Contents"], [
        ["road_safety.py", "Traffic simulation and safety analysis"],
        ["data/road_safety/", "Monthly counts and intersection register"],
        ["outputs/road_safety/", "Reconciled records, tables, figures and console output"],
        ["data/README.md", "Variable definitions, units and missing values"],
        ["src/course_methods.py and src/figures.py", "Analytical methods and plotting code"],
        ["src/build_report.py", "Rebuilds this report from the saved outputs"],
    ], [224, WIDTH-224])
    url = "https://github.com/tejassinghbhati/dmv-pedestrian-safety"
    r.paragraph(url, "Sans", 9.2, 13, 10, href=url)


def console_output(r):
    r.page("Appendix A. Console output")
    log = (OUTPUT / "console.txt").read_text(encoding="utf-8")
    lines = []
    for line in log.splitlines():
        lines.extend(textwrap.wrap(line, width=91, subsequent_indent="  ",
                                   break_on_hyphens=False) or [""])
    r.code(lines, size=8.4, leading=12)
    r.heading("Reproducing this run")
    r.code(["python -m pip install -r requirements.txt", "python road_safety.py",
            "python src/build_report.py"], size=9, leading=14)


def main():
    fonts()
    report = Report()
    metrics = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))
    study_report(report, metrics)
    techniques(report, metrics)
    console_output(report)
    source_listings(report, [ROOT / "road_safety.py", ROOT / "src/course_methods.py",
                             ROOT / "src/figures.py"])
    contents(report, metrics)
    report.write(PDF, TITLE, "Data Mining and Visualization | Section 13 | Topic 43 | IIIT Sonepat")
    print(PDF)


if __name__ == "__main__":
    main()
