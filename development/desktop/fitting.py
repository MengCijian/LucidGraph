"""Fit original numeric values; never transform or replace the measured series."""
from .data import InputError

FIT_TYPES = {
    "none": "不拟合",
    "linear": "线性",
    "exponential": "指数",
    "logarithmic": "对数",
    "polynomial2": "二次多项式",
    "power": "幂函数",
}


def _fit_metrics(y_true, y_pred) -> dict:
    import numpy as np
    residuals = y_true - y_pred
    ss_res = float(np.dot(residuals, residuals))
    rmse = float(np.sqrt(ss_res / len(y_true)))
    centered = y_true - y_true.mean()
    ss_tot = float(np.dot(centered, centered))
    if ss_tot <= 0:
        r_squared = 1.0 if ss_res <= 1e-24 else 0.0
    else:
        r_squared = float(1.0 - ss_res / ss_tot)
    return {"r_squared": r_squared, "rmse": rmse}


def fit_curve(x_values, y_values, method):
    import numpy as np
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = x[valid], y[valid]
    if method not in FIT_TYPES or method == "none":
        raise InputError("拟合类型无效。")
    minimum = 3 if method in ("exponential", "polynomial2", "power") else 2
    min_unique = 3 if method == "polynomial2" else 2
    if len(x) < minimum or len(np.unique(x)) < min_unique:
        raise InputError(f"{FIT_TYPES[method]}拟合至少需要 {minimum} 个有效点和 {min_unique} 个不同的 X 值。")
    if method == "logarithmic" and (x <= 0).any():
        raise InputError("对数拟合 y = a·ln(x) + b 要求所有有效 X 大于零。")
    if method == "power" and (x <= 0).any():
        raise InputError("幂函数拟合 y = a·x^b 要求所有有效 X 大于零。")
    grid = np.linspace(float(x.min()), float(x.max()), 300)
    if method in ("linear", "logarithmic"):
        basis = np.log(x) if method == "logarithmic" else x
        centered = basis - basis.mean()
        denominator = np.dot(centered, centered)
        if not np.isfinite(denominator) or denominator <= 0:
            raise InputError("X 的变化范围不足，无法稳定拟合。")
        slope = float(np.dot(centered, y - y.mean()) / denominator)
        intercept = float(y.mean() - slope * basis.mean())
        y_hat = y.mean() + slope * centered
        predicted = y.mean() + slope * ((np.log(grid) if method == "logarithmic" else grid) - basis.mean())
        parameters = {"slope": slope, "intercept": intercept}
        equation = "y = k*x + b" if method == "linear" else "y = a*ln(x) + b"
    elif method == "polynomial2":
        center, scale = float(x.mean()), float(np.ptp(x))
        if not np.isfinite(scale) or scale <= 0:
            raise InputError("X 的变化范围不足，无法稳定拟合。")
        t = (x - center) / scale
        c2_t, c1_t, c0_t = map(float, np.polyfit(t, y, 2))
        y_hat = (c2_t * t + c1_t) * t + c0_t
        tg = (grid - center) / scale
        predicted = (c2_t * tg + c1_t) * tg + c0_t
        # 还原到原始 X 坐标系：a*x^2 + b*x + c
        a = float(c2_t / (scale ** 2))
        b = float(c1_t / scale - 2.0 * c2_t * center / (scale ** 2))
        c = float(c0_t - c1_t * center / scale + c2_t * (center ** 2) / (scale ** 2))
        parameters = {"a": a, "b": b, "c": c}
        equation = "y = a*x^2 + b*x + c"
    elif method == "power":
        import warnings
        from scipy.optimize import curve_fit, OptimizeWarning
        x_scale = float(np.exp(np.mean(np.log(x))))
        y_scale = float(np.max(np.abs(y)))
        if not np.isfinite(x_scale) or x_scale <= 0 or not np.isfinite(y_scale) or y_scale == 0:
            raise InputError("幂函数拟合需要正的有限 X 范围及非全零 Y。")
        u, values = x / x_scale, y / y_scale
        nonzero = values != 0
        if nonzero.sum() >= 2 and np.ptp(np.log(u[nonzero])) > 0:
            exp_init = float(np.polyfit(np.log(u[nonzero]), np.log(np.abs(values[nonzero])), 1)[0])
        else:
            exp_init = 1.0
        exp_init = float(np.clip(exp_init, -20.0, 20.0))
        amp_init = float(np.median(values / np.power(u, exp_init)))
        if not np.isfinite(amp_init) or amp_init == 0:
            amp_init = float(values[np.argmax(np.abs(values))])

        def model(domain, amp, exponent):
            return amp * np.exp(np.clip(exponent * np.log(domain), -350.0, 350.0))

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", OptimizeWarning)
                params_fit, _ = curve_fit(model, u, values, p0=(amp_init, exp_init), method="trf", max_nfev=20000)
            amp, exponent = map(float, params_fit)
            y_hat = model(u, amp, exponent) * y_scale
            predicted = model(grid / x_scale, amp, exponent) * y_scale
            coeff = float(amp * y_scale / np.power(x_scale, exponent))
            parameters = {"a": coeff, "b": exponent}
            equation = "y = a * x^b"
        except (ValueError, RuntimeError, OptimizeWarning, FloatingPointError, OverflowError) as error:
            raise InputError("幂函数拟合未能稳定收敛，请检查数据或更换拟合类型。") from error
    else:
        # Center/scale X and Y for numerical stability; optimize squared error in
        # original Y space, rather than imposing a log-Y noise model.
        import warnings
        from scipy.optimize import curve_fit, OptimizeWarning
        center, scale = float(x.mean()), float(np.ptp(x))
        y_scale = float(np.max(np.abs(y)))
        if not np.isfinite(scale) or scale <= 0 or not np.isfinite(y_scale) or y_scale == 0:
            raise InputError("指数拟合需要有限的 X 范围及非全零 Y。")
        t, values = (x - center) / scale, y / y_scale
        nonzero = values != 0
        beta = float(np.polyfit(t[nonzero], np.log(np.abs(values[nonzero])), 1)[0]) if nonzero.sum() >= 2 and np.ptp(t[nonzero]) > 0 else 0.
        beta = float(np.clip(beta, -30, 30))
        amplitude = float(np.median(values / np.exp(beta * t)))
        if amplitude == 0:
            amplitude = float(values[np.argmax(np.abs(values))])

        def model(domain, amplitude, rate):
            return amplitude * np.exp(np.clip(rate * domain, -350, 350))

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", OptimizeWarning)
                parameters_fit, _ = curve_fit(model, t, values, p0=(amplitude, beta), method="trf", max_nfev=20000)
            amplitude, rate = map(float, parameters_fit)
            y_hat = model(t, amplitude, rate) * y_scale
            predicted = model((grid - center) / scale, amplitude, rate) * y_scale
            parameters = {"amplitude_at_reference": amplitude * y_scale, "reference_x": center, "rate": rate / scale}
            equation = "y = amplitude_at_reference * exp(rate * (x-reference_x))"
        except (ValueError, RuntimeError, OptimizeWarning, FloatingPointError) as error:
            raise InputError("指数拟合未能稳定收敛，请检查数据或更换拟合类型。") from error
    metrics = _fit_metrics(y, y_hat)
    if (
        not np.isfinite(predicted).all()
        or not all(np.isfinite(value) for value in parameters.values())
        or not all(np.isfinite(value) for value in metrics.values())
    ):
        raise InputError("拟合结果超出有限数值范围。")
    return grid, predicted, {
        "method": method,
        "points": len(x),
        "x_range": [float(x.min()), float(x.max())],
        "equation": equation,
        "parameters": parameters,
        **metrics,
    }
