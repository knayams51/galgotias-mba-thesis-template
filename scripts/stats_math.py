"""Pure-NumPy and standard-library exact statistical computations with optional SciPy acceleration."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

try:
    from scipy import stats as _scipy_stats  # type: ignore
except ImportError:  # pragma: no cover - verified pure-Python fallback
    _scipy_stats = None


def _betacf(a: float, b: float, x: float) -> float:
    """Evaluate continued fraction for the incomplete beta function (Lentz's method)."""
    max_iter = 200
    eps = 3.0e-12
    fpmin = 1.0e-30

    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d

    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c

        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Compute the regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def gammaincc(a: float, x: float) -> float:
    """Compute the regularized upper incomplete gamma function Q(a, x) = 1 - P(a, x)."""
    if x <= 0.0:
        return 1.0
    if x < a + 1.0:
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(300):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-12:
                break
        p = total * math.exp(-x + a * math.log(x) - math.lgamma(a))
        return max(0.0, min(1.0, 1.0 - p))

    fpmin = 1.0e-30
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    q = math.exp(-x + a * math.log(x) - math.lgamma(a)) * h
    return max(0.0, min(1.0, q))


def t_pvalue_two_tailed(t_stat: float, df: float) -> float:
    """Return exact two-tailed p-value for Student's t statistic."""
    if _scipy_stats is not None:
        return float(2.0 * _scipy_stats.t.sf(abs(t_stat), df))
    if df <= 0:
        return 1.0
    x = df / (df + t_stat * t_stat)
    return max(0.0, min(1.0, betainc(df / 2.0, 0.5, x)))


def f_pvalue(f_stat: float, df1: float, df2: float) -> float:
    """Return upper-tail p-value for the F distribution."""
    if f_stat <= 0 or df1 <= 0 or df2 <= 0:
        return 1.0
    if _scipy_stats is not None:
        return float(_scipy_stats.f.sf(f_stat, df1, df2))
    x = df2 / (df2 + df1 * f_stat)
    return max(0.0, min(1.0, betainc(df2 / 2.0, df1 / 2.0, x)))


def chi2_pvalue(chi2_stat: float, df: int) -> float:
    """Return upper-tail p-value for the Chi-square distribution."""
    if chi2_stat <= 0 or df <= 0:
        return 1.0
    if _scipy_stats is not None:
        return float(_scipy_stats.chi2.sf(chi2_stat, df))
    return gammaincc(df / 2.0, chi2_stat / 2.0)


def cronbach_alpha(matrix: np.ndarray) -> float:
    """Compute Cronbach's alpha reliability coefficient across item columns (n_obs x n_items)."""
    if matrix.ndim != 2 or matrix.shape[1] < 2 or matrix.shape[0] < 2:
        return float("nan")
    k = matrix.shape[1]
    item_vars = np.var(matrix, axis=0, ddof=1)
    total_var = float(np.var(np.sum(matrix, axis=1), ddof=1))
    if total_var <= 0:
        return 0.0
    return float((k / (k - 1.0)) * (1.0 - float(np.sum(item_vars)) / total_var))


def pearson_corr(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Compute Pearson correlation r, t-statistic, and exact two-tailed p-value."""
    mask = np.isfinite(x) & np.isfinite(y)
    xv, yv = x[mask], y[mask]
    n = len(xv)
    if n < 3:
        return {"n": float(n), "r": float("nan"), "t": float("nan"), "p": 1.0}
    r = float(np.corrcoef(xv, yv)[0, 1])
    r_clamped = max(-0.999999999, min(0.999999999, r))
    df = n - 2
    t_stat = r_clamped * math.sqrt(df / (1.0 - r_clamped * r_clamped))
    p = t_pvalue_two_tailed(t_stat, df)
    return {"n": float(n), "r": r, "t": t_stat, "p": p}


def independent_ttest(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """Compute Welch's two-sample t-test (unequal variance) with exact p-value."""
    a_v = a[np.isfinite(a)]
    b_v = b[np.isfinite(b)]
    n1, n2 = len(a_v), len(b_v)
    if n1 < 2 or n2 < 2:
        return {"t": float("nan"), "df": 0.0, "p": 1.0}
    m1, m2 = float(np.mean(a_v)), float(np.mean(b_v))
    v1, v2 = float(np.var(a_v, ddof=1)), float(np.var(b_v, ddof=1))
    se = math.sqrt(v1 / n1 + v2 / n2)
    if se == 0:
        return {"t": 0.0, "df": float(n1 + n2 - 2), "p": 1.0}
    t_stat = (m1 - m2) / se
    num = (v1 / n1 + v2 / n2) ** 2
    den = ((v1 / n1) ** 2) / (n1 - 1) + ((v2 / n2) ** 2) / (n2 - 1)
    df = num / den if den > 0 else float(n1 + n2 - 2)
    return {"t": t_stat, "df": df, "p": t_pvalue_two_tailed(t_stat, df), "mean_1": m1, "mean_2": m2}


def oneway_anova(groups: list[np.ndarray]) -> dict[str, Any]:
    """Compute one-way ANOVA F-statistic, df1, df2, and p-value across k groups."""
    clean_groups = [g[np.isfinite(g)] for g in groups if len(g[np.isfinite(g)]) > 0]
    k = len(clean_groups)
    n_total = sum(len(g) for g in clean_groups)
    if k < 2 or n_total <= k:
        return {"f": float("nan"), "df1": 0, "df2": 0, "p": 1.0}

    all_vals = np.concatenate(clean_groups)
    grand_mean = float(np.mean(all_vals))
    ss_between = sum(len(g) * (float(np.mean(g)) - grand_mean) ** 2 for g in clean_groups)
    ss_within = sum(float(np.sum((g - np.mean(g)) ** 2)) for g in clean_groups)
    df1 = k - 1
    df2 = n_total - k
    ms_between = ss_between / df1
    ms_within = ss_within / df2
    f_stat = ms_between / ms_within if ms_within > 0 else 0.0
    return {
        "f": f_stat,
        "df1": df1,
        "df2": df2,
        "p": f_pvalue(f_stat, df1, df2),
        "ss_between": ss_between,
        "ss_within": ss_within,
    }


def chi_square_independence(contingency: np.ndarray) -> dict[str, Any]:
    """Compute Pearson's Chi-square test of independence on a 2D contingency matrix."""
    obs = np.asarray(contingency, dtype=float)
    total = float(np.sum(obs))
    if obs.ndim != 2 or total <= 0 or obs.shape[0] < 2 or obs.shape[1] < 2:
        return {"chi2": float("nan"), "df": 0, "p": 1.0}
    row_sums = obs.sum(axis=1, keepdims=True)
    col_sums = obs.sum(axis=0, keepdims=True)
    expected = (row_sums @ col_sums) / total
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(expected > 0, (obs - expected) ** 2 / expected, 0.0)
    chi2_stat = float(np.sum(terms))
    df = (obs.shape[0] - 1) * (obs.shape[1] - 1)
    return {"chi2": chi2_stat, "df": df, "p": chi2_pvalue(chi2_stat, df)}


def ols_regression(X_raw: np.ndarray, y: np.ndarray, names: list[str]) -> dict[str, Any]:
    """Fit OLS multiple regression y = b0 + b*X with R2, Adj R2, F-test, t-tests, and VIF."""
    mask = np.isfinite(y) & np.all(np.isfinite(X_raw), axis=1)
    X_clean = X_raw[mask]
    y_clean = y[mask]
    n, p = X_clean.shape
    if n <= p + 2:
        raise ValueError(f"Insufficient observations ({n}) for {p} predictors.")

    X = np.column_stack([np.ones(n), X_clean])
    beta, *_ = np.linalg.lstsq(X, y_clean, rcond=None)
    y_hat = X @ beta
    residuals = y_clean - y_hat

    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((y_clean - np.mean(y_clean)) ** 2))
    ss_reg = ss_tot - ss_res

    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    adj_r2 = 1.0 - ((1.0 - r2) * (n - 1) / (n - p - 1))
    df1 = p
    df2 = n - p - 1
    mse = ss_res / df2
    msr = ss_reg / df1
    f_stat = msr / mse if mse > 0 else 0.0
    model_p = f_pvalue(f_stat, df1, df2)

    xtx_inv = np.linalg.pinv(X.T @ X)
    se = np.sqrt(np.maximum(0.0, np.diag(xtx_inv) * mse))

    # Standardized beta weights & VIF for predictors
    y_sd = float(np.std(y_clean, ddof=1))
    vifs: list[float | None] = [None]
    std_betas: list[float | None] = [None]
    for j in range(p):
        xj_sd = float(np.std(X_clean[:, j], ddof=1))
        std_betas.append(float(beta[j + 1] * xj_sd / y_sd) if y_sd > 0 else 0.0)
        if p == 1:
            vifs.append(1.0)
        else:
            others = np.delete(X_clean, j, axis=1)
            Xo = np.column_stack([np.ones(n), others])
            bo, *_ = np.linalg.lstsq(Xo, X_clean[:, j], rcond=None)
            r2_j = 1.0 - float(np.sum((X_clean[:, j] - Xo @ bo) ** 2)) / max(
                1e-12, float(np.sum((X_clean[:, j] - np.mean(X_clean[:, j])) ** 2))
            )
            vifs.append(1.0 / max(1e-6, 1.0 - r2_j))

    labels = ["Intercept"] + names
    coef_rows = []
    for idx, label in enumerate(labels):
        t_val = float(beta[idx] / se[idx]) if se[idx] > 0 else 0.0
        p_val = t_pvalue_two_tailed(t_val, df2)
        coef_rows.append(
            {
                "term": label,
                "b": float(beta[idx]),
                "se": float(se[idx]),
                "std_beta": std_betas[idx],
                "t": t_val,
                "p": p_val,
                "vif": vifs[idx],
            }
        )

    return {
        "n": int(n),
        "p_predictors": int(p),
        "r": math.sqrt(max(0.0, r2)),
        "r2": r2,
        "adj_r2": adj_r2,
        "f": f_stat,
        "df1": df1,
        "df2": df2,
        "model_p": model_p,
        "coefficients": coef_rows,
    }
