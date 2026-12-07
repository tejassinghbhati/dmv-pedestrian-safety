"""Shared lab methods. Exploratory extracts and holdout model inputs are kept separate."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.experimental import enable_iterative_imputer  # noqa: F401 (enables estimator)
from sklearn.impute import IterativeImputer, KNNImputer, SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[1]
SEED = 12413036


def folders(study):
    raw = ROOT / "data" / study
    out = ROOT / "outputs" / study
    for folder in (raw, out):
        folder.mkdir(parents=True, exist_ok=True)
    return raw, out


def csv(frame, path):
    frame.to_csv(path, index=False, float_format="%.8g")


def reconcile(facts, register, key, row_key, bounds):
    """Register stores canonical zones. Use a validated many-to-one key join."""
    raw_count = len(facts)
    facts[key] = facts[key].str.strip().str.upper()
    facts = facts.drop_duplicates().copy()
    if facts.duplicated(row_key).any():
        raise ValueError("Conflicting observation keys need investigation")
    merged = facts.merge(register, on=key, validate="many_to_one", how="left",
                         indicator=True)
    if not merged["_merge"].eq("both").all():
        raise ValueError("Unmatched register key")
    merged = merged.drop(columns="_merge")
    lines = [f"Raw rows {raw_count}, exact duplicates removed {raw_count-len(merged)}",
             f"Canonical rows {len(merged)}, unmatched keys 0",
             f"Zone conflicts resolved from register {(merged.reported_zone != merged.zone).sum()}"]
    for col, (lo, hi) in bounds.items():
        invalid = merged[col].notna() & ~merged[col].between(lo, hi)
        lines.append(f"{col} | raw missing {merged[col].isna().sum()}, invalid {invalid.sum()}")
        merged.loc[invalid, col] = np.nan
    return merged, lines


def model_lab(df, features, target, group, stratum, duplicate, association, out):
    """Keep whole sites/units together. Every learned transform uses training data."""
    rng = np.random.default_rng(SEED)
    train, test = next(GroupShuffleSplit(n_splits=1, test_size=.25,
                                         random_state=SEED).split(df, groups=df[group]))
    tr, te = df.iloc[train], df.iloc[test]
    x, xt = tr[features], te[features]
    y, yt = tr[target], te[target]
    assert set(tr[group]).isdisjoint(te[group])
    cols = features
    # Mask observed training cells and compare reconstructions in each variable's units.
    hidden = (rng.random(x.shape) < .10) & np.isfinite(x.to_numpy())
    observed = x.mask(hidden)
    scale = RobustScaler().fit(observed)
    masked = scale.transform(observed)
    methods = {"mean": SimpleImputer(strategy="mean"),
               "median": SimpleImputer(strategy="median"), "kNN": KNNImputer(n_neighbors=5),
               "regression": IterativeImputer(estimator=LinearRegression(),
                                               max_iter=15, random_state=SEED)}
    imputation = []
    for label, imp in methods.items():
        guess = scale.inverse_transform(imp.fit_transform(masked))
        for j, name in enumerate(cols):
            err = mean_absolute_error(x[name].to_numpy()[hidden[:, j]], guess[hidden[:, j], j])
            imputation.append([label, name, int(hidden[:, j].sum()), err])
    csv(pd.DataFrame(imputation, columns=["method", "variable", "masked_cells", "MAE"]),
        out / "imputation_comparison.csv")

    pipe = make_pipeline(SimpleImputer(strategy="median"), RobustScaler(), LinearRegression())
    pipe.fit(x, y)
    prediction = pipe.predict(xt)
    # Express fitted coefficients per original measurement unit after median imputation.
    scaler = pipe[1]
    slopes = pipe[-1].coef_ / scaler.scale_
    intercept = pipe[-1].intercept_ - np.dot(slopes, scaler.center_)
    csv(pd.DataFrame({"term": ["intercept", *features], "coefficient": [intercept, *slopes]}),
        out / "regression_coefficients.csv")
    pred = pd.DataFrame({group: te[group], "observed": yt, "predicted": prediction})
    csv(pred, out / "holdout_predictions.csv")
    prep = pipe[:-1]
    z = prep.transform(x)
    pca = PCA(n_components=2).fit(z)
    kmeans = KMeans(n_clusters=3, n_init=10, random_state=SEED).fit(z)
    centers = pd.DataFrame(prep[-1].inverse_transform(kmeans.cluster_centers_), columns=cols)
    centers.insert(0, "train_rows", np.bincount(kmeans.labels_, minlength=3))
    csv(centers, out / "cluster_centroids.csv")
    loadings = pd.DataFrame(pca.components_.T, columns=["PC1_loading", "PC2_loading"])
    loadings.insert(0, "variable", cols)
    csv(loadings, out / "pca_loadings.csv")
    # Equal-fraction sample within strata and a supervised one-variable discretisation.
    sampled = pd.concat([g.sample(frac=.25, random_state=SEED)
                         for _, g in tr.groupby(stratum, sort=True)])
    csv(sampled, out / "stratified_training_sample.csv")
    v = x[cols[0]].dropna()
    binned = pd.DataFrame({"value": v, "bin": pd.qcut(v, 5, duplicates="drop")})
    binned["smoothed"] = binned.groupby("bin", observed=True).value.transform("median")
    csv(binned, out / "bin_smoothing.csv")
    tree = DecisionTreeRegressor(max_leaf_nodes=4, min_samples_leaf=15, random_state=SEED)
    tree.fit(v.to_frame(), y.loc[v.index])
    cuts = sorted(tree.tree_.threshold[tree.tree_.children_left != -1].tolist())
    q1, q3 = v.quantile([.25, .75])
    iqr = q3 - q1
    r_dup = tr[[cols[0], duplicate]].corr().iloc[0, 1]
    contingency = pd.crosstab(tr[stratum], tr[association])
    chi, chi_p, chi_df, _ = stats.chi2_contingency(contingency)
    return dict(train=len(tr), test=len(te), train_groups=tr[group].nunique(),
                test_groups=te[group].nunique(), mae=mean_absolute_error(yt, prediction),
                baseline=mean_absolute_error(yt, np.repeat(y.median(), len(yt))),
                r2=r2_score(yt, prediction), variance=pca.explained_variance_ratio_.tolist(),
                thresholds=cuts, sample=len(sampled), zflag=int((abs(stats.zscore(v)) > 3).sum()),
                iqrflag=int((~v.between(q1-1.5*iqr, q3+1.5*iqr)).sum()), duplicate_r=r_dup,
                chi=chi, chi_p=chi_p, chi_df=int(chi_df), feature=cols[0], target=target)


def cube(df, levels, selection, numerator, denominator, multiplier, out):
    """Aggregate the numerator and denominator before dividing at each level."""
    def aggregate(frame, by):
        sums = frame.groupby(by, as_index=False)[[numerator, denominator]].sum()
        sums["measure"] = multiplier * sums[numerator] / sums[denominator]
        return sums
    a, b, c = levels
    detail = aggregate(df, levels)
    views = {"drill_down": detail, "roll_up": aggregate(df, [a]),
             "slice": detail[detail[b].eq(selection[0])],
             "dice": detail[detail[b].eq(selection[0]) & detail[c].isin(selection[1])],
             "pivot": aggregate(df, [a, b]).pivot(index=a, columns=b, values="measure")
                        .reset_index()}
    for label, frame in views.items():
        csv(frame, out / f"cube_{label}.csv")


def output_log(lines, metrics, out):
    import json
    (out / "results.json").write_text(json.dumps(metrics, indent=2, allow_nan=False),
                                      encoding="utf-8")
    buffer = StringIO()
    with redirect_stdout(buffer):
        for line in lines:
            print(line)
        for key, value in metrics.items():
            if key != "model":
                print(f"{key} = {value}")
        for key, value in metrics["model"].items():
            print(f"model.{key} = {value}")
    (out / "console.txt").write_text(buffer.getvalue(), encoding="utf-8")
    print(buffer.getvalue(), end="")
