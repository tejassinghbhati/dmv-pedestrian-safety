"""Topic 43. Simulate an intersection panel and evaluate pedestrian safety outcomes."""
import json

import numpy as np
import pandas as pd
from scipy import stats

from src.course_methods import SEED, csv, cube, folders, model_lab, output_log, reconcile
from src.figures import COLORS, INK, TEAL, distributions, export, panels

ARMS = ["Comparison", "Red-light", "Speed", "Alcohol"]
ZONES = ["Central", "East", "West"]
SCALE = 100_000


def generate(raw):
    rng = np.random.default_rng(SEED)
    registry, records = [], []
    months = pd.date_range("2024-01-01", periods=24, freq="MS")
    for i in range(72):
        zone, arm = ZONES[i // 24], ARMS[(i // 6) % 4]
        site = f"J{i+1:03}"
        crossings = rng.uniform(32000, 80000)
        base_speed = rng.normal(42, 4)
        risk = rng.uniform(.8, 1.4)
        readiness = rng.uniform(.72, .99)
        registry.append({"asset": {"id": site, "zone": zone},
                         "plan": {"arm": arm, "start": None if arm == ARMS[0] else "2025-01"}})
        for t, month in enumerate(months):
            active = arm != ARMS[0] and t >= 12
            season = np.sin(2*np.pi*t/12)
            volume = int(crossings * (1 + .08*season) * rng.uniform(.90, 1.10))
            uptime = np.clip(rng.normal(readiness, .055), .45, 1) if active else np.nan
            lag = int(rng.integers(1, 7)) if active else np.nan
            effect = [0, .25, .33, .17][ARMS.index(arm)]
            reliability = uptime * (1 - .04*(lag-1)) if active else 0
            speed = rng.normal(base_speed - 4*effect*reliability, 2)
            rate = 12*risk*(1+.06*season)*(1-.05*(t >= 12))*(1-effect*reliability)
            crashes = rng.poisson(volume*rate/SCALE)
            fatal, serious, _ = rng.multinomial(crashes, [.07, .26, .67])
            records.append([site, str(month.date())[:7], zone, volume, speed, speed*1.002,
                            rng.uniform(.04, .42), uptime, lag, crashes, serious, fatal])
    df = pd.DataFrame(records, columns=["site_id", "month", "reported_zone", "crossings",
                      "speed_kmh", "speed_copy", "heavy_share", "uptime", "review_days",
                      "crashes", "serious", "fatal"])
    # Separate casualty counts allow more than one pedestrian to be harmed in a crash.
    casualties = np.random.default_rng(np.random.SeedSequence([SEED, 43]))
    df["deaths"] = df.fatal + casualties.binomial(df.fatal, .04)
    df["serious_injuries"] = (df.serious + casualties.binomial(df.serious, .07)
                              + casualties.binomial(df.fatal, .12))
    # Inject known measurement defects while keeping exposure and outcome counts intact.
    for col in ["speed_kmh", "heavy_share"]:
        df.loc[rng.choice(df.index, 65, replace=False), col] = np.nan
    df.loc[rng.choice(df.index, 7, replace=False), "speed_kmh"] = 155
    df.loc[rng.choice(df.index, 16, replace=False), "site_id"] = df.site_id.str.lower()+" "
    bad = rng.choice(df.index, 15, replace=False)
    df.loc[bad, "reported_zone"] = "Unverified"
    csv(pd.concat([df, df.iloc[:8]]), raw / "monthly_counts.csv")
    (raw / "site_register.json").write_text(json.dumps(registry, indent=2), encoding="utf-8")


def rates(df, keys):
    outcomes = ["crashes", "serious", "fatal", "deaths", "serious_injuries"]
    tab = df.groupby(keys, as_index=False)[["crossings", *outcomes]].sum()
    for metric in outcomes:
        tab[metric+"_rate"] = SCALE*tab[metric]/tab.crossings
    return tab


def main():
    raw, out = folders("road_safety")
    generate(raw)
    register = pd.json_normalize(json.loads((raw / "site_register.json").read_text()))
    register = register.rename(columns={"asset.id": "site_id", "asset.zone": "zone",
                               "plan.arm": "arm", "plan.start": "start"})
    df, audit = reconcile(pd.read_csv(raw / "monthly_counts.csv"), register, "site_id",
                          ["site_id", "month"], {"speed_kmh": (5, 100), "heavy_share": (0, 1)})
    df["period"] = np.where(df.month < "2025-01", "Before", "After")
    df["quarter"] = pd.PeriodIndex(df.month, freq="M").asfreq("Q").astype(str)
    df["crash_rate"] = SCALE*df.crashes/df.crossings
    df["speed_arm"] = np.where(df.arm.eq("Speed"), "Speed plan", "Other")
    assert (df.serious + df.fatal <= df.crashes).all()
    csv(df, out / "reconciled.csv")
    tab = rates(df, ["arm", "period"])
    csv(tab, out / "arm_period_rates.csv")
    site = rates(df, ["site_id", "zone", "arm", "period"])
    wide = site.pivot(index=["site_id", "zone", "arm"], columns="period",
                      values="crashes_rate").reset_index()
    wide["change"] = wide.After-wide.Before
    csv(wide.sort_values("After", ascending=False), out / "site_changes.csv")
    arrays = [wide.loc[wide.arm == g, "change"].to_numpy() for g in ARMS]
    f, p = stats.f_oneway(*arrays)
    # Resample whole site-level changes within each arm for the comparative interval.
    rng = np.random.default_rng(SEED)
    boot = [rng.choice(v, (3000, len(v)), replace=True).mean(axis=1) for v in arrays]
    treated = np.vstack(boot[1:]).mean(axis=0)
    interval = np.quantile(treated-boot[0], [.025, .975])
    active = df.dropna(subset=["uptime"]).copy()
    ops = active.groupby("arm")[["uptime", "review_days"]].mean()
    csv(ops.reset_index(), out / "operations.csv")
    pre = df[df.period == "Before"].groupby("site_id").agg(
        speed=("speed_kmh", "mean"), crashes=("crashes", "sum"), exposure=("crossings", "sum"))
    corr = stats.pearsonr(pre.speed, SCALE*pre.crashes/pre.exposure)
    model = model_lab(df, ["speed_kmh", "heavy_share", "crossings"], "crash_rate",
                      "site_id", "arm", "speed_copy", "speed_arm", out)
    cube(df, ["zone", "period", "arm"], ("After", ["Speed", "Red-light"]),
         "crashes", "crossings", SCALE, out)
    distributions(wide, "change", "arm", ARMS, "Change in crashes per 100,000 crossings", out)

    fig, axes = panels()
    trend, severity, hot, tech = axes.flat
    quarterly = rates(df, ["quarter", "arm"])
    for g, color in zip(ARMS, COLORS):
        part = quarterly[quarterly.arm == g]
        trend.plot(range(8), part.crashes_rate, marker="o", ms=3, label=g, color=color)
    trend.axvline(3.5, color="grey", linestyle="--", lw=.8)
    trend.set_xticks([0, 2, 4, 6], ["24 Q1", "24 Q3", "25 Q1", "25 Q3"])
    trend.set(title="A   Pedestrian crashes across rollout", ylabel="Per 100,000 crossings")
    trend.legend(frameon=False, fontsize=7, ncol=2)
    pos = np.arange(4)
    for j, period in enumerate(["Before", "After"]):
        vals = tab[tab.period == period].set_index("arm").loc[ARMS]
        severity.bar(pos+.35*j, vals.serious_rate+vals.fatal_rate, .35,
                     color=COLORS[j], label=period)
    severity.set_xticks(pos+.175, ARMS)
    severity.set(title="B   Fatal or serious crashes", ylabel="Per 100,000 crossings")
    severity.legend(frameon=False)
    ranked = wide.nlargest(5, "After").sort_values("After")
    hot.barh(ranked.site_id, ranked.After, color=TEAL)
    hot.set(title="C   Five highest post-period rates", xlabel="Crashes per 100,000 crossings")
    tech.bar(ops.index, 100*ops.uptime, color=INK)
    tech.set(title="D   Average system uptime after rollout", ylabel="Scheduled time online (%)",
             ylim=(0, 100))
    export(fig, out / "dashboard.png")
    metrics = dict(sites=72, months=24, crossings=int(df.crossings.sum()),
                   crashes=int(df.crashes.sum()), serious=int(df.serious.sum()),
                   fatal=int(df.fatal.sum()), contrast=float(np.mean(arrays[1:])-np.mean(arrays[0])),
                   ci=interval.tolist(), anova_f=float(f), anova_p=float(p),
                   corr=float(corr.statistic), corr_p=float(corr.pvalue),
                   low_uptime=int((active.uptime < .8).sum()), active_months=len(active),
                   long_review=int((active.review_days > 4).sum()), model=model)
    output_log(audit, metrics, out)


if __name__ == "__main__":
    main()
