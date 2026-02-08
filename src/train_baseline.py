from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .db import get_engine, load_env, test_connection
from .features import fetch_train_rows, split_by_engine
from .plotting import ensure_dir, save_fig
from .utils import info


def plot_pred_vs_true(y_true: np.ndarray, y_pred: np.ndarray, out_path: Path, title: str) -> None:
    """Save a scatter plot of predicted vs true RUL."""
    fig = plt.figure()
    ax = fig.add_subplot(111)

    ax.scatter(y_true, y_pred, s=10)
    ax.set_title(title)
    ax.set_xlabel("True RUL")
    ax.set_ylabel("Predicted RUL")

    save_fig(fig, out_path)


def evaluate_one(
    engine,
    dataset: str,
    model_key: str,
    val_frac: float,
    seed: int,
    alpha: float,
    n_estimators: int,
    max_depth: int | None,
) -> dict:
    """
    Train + evaluate one model on one dataset (leakage-safe split by unit_id).
    Returns metrics as a dict so we can build a comparison table.
    """
    df = fetch_train_rows(engine, dataset=dataset)
    split = split_by_engine(df, val_frac=val_frac, seed=seed)

    if model_key == "ridge":
        model = Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                ("ridge", Ridge(alpha=alpha, random_state=seed)),
            ]
        )
        model_name = "Ridge"
    elif model_key == "rf":
        model = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=seed,
            n_jobs=-1,
        )
        model_name = "RandomForest"
    else:
        raise ValueError(f"Unknown model_key: {model_key}")

    model.fit(split.X_train, split.y_train)
    y_pred = model.predict(split.X_val)

    mae = mean_absolute_error(split.y_val, y_pred)
    rmse = np.sqrt(mean_squared_error(split.y_val, y_pred))

    return {
        "dataset": dataset,
        "model": model_name,
        "model_key": model_key,
        "val_frac": float(val_frac),
        "seed": int(seed),
        "mae": float(mae),
        "rmse": float(rmse),
        "n_val_engines": int(len(split.val_unit_ids)),
        "n_val_rows": int(len(split.X_val)),
    }


def main() -> None:
    """
    Evaluate Ridge and RandomForest baselines across multiple datasets
    using training rows pulled from Postgres.

    Example:
      python -m src.train_baseline --datasets FD001 FD002 FD003 FD004 --models ridge rf --save-plots
    """
    parser = argparse.ArgumentParser(description="Train baseline RUL models from Postgres data")

    # Experiment control
    parser.add_argument("--datasets", nargs="+", default=["FD001"], help="Datasets: FD001 FD002 FD003 FD004")
    parser.add_argument(
        "--models",
        nargs="+",
        choices=["ridge", "rf"],
        default=["ridge", "rf"],
        help="Which models to run",
    )
    parser.add_argument("--val-frac", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)

    # Ridge params
    parser.add_argument("--alpha", type=float, default=1.0, help="Ridge regularization strength")

    # RF params
    parser.add_argument("--n-estimators", type=int, default=300)
    parser.add_argument("--max-depth", type=int, default=None)

    # Outputs
    parser.add_argument("--figures-dir", default="figures")
    parser.add_argument("--save-plots", action="store_true", help="Save pred-vs-true plots for each run")
    parser.add_argument("--out-metrics", default="outputs/metrics/baseline_metrics.csv")

    args = parser.parse_args()

    load_env(".env")
    engine = get_engine()
    test_connection(engine)

    results: list[dict] = []

    for ds in args.datasets:
        for mk in args.models:
            info(f"Running {mk} on {ds} ...")
            row = evaluate_one(
                engine=engine,
                dataset=ds,
                model_key=mk,
                val_frac=args.val_frac,
                seed=args.seed,
                alpha=args.alpha,
                n_estimators=args.n_estimators,
                max_depth=args.max_depth,
            )
            info(f"  -> MAE={row['mae']:.3f} RMSE={row['rmse']:.3f}")
            results.append(row)

            if args.save_plots:
                # Re-train quickly to generate the plot for this (dataset, model)
                df = fetch_train_rows(engine, dataset=ds)
                split = split_by_engine(df, val_frac=args.val_frac, seed=args.seed)

                if mk == "ridge":
                    model = Pipeline(
                        steps=[
                            ("scaler", StandardScaler()),
                            ("ridge", Ridge(alpha=args.alpha, random_state=args.seed)),
                        ]
                    )
                    model_name = "Ridge"
                else:
                    model = RandomForestRegressor(
                        n_estimators=args.n_estimators,
                        max_depth=args.max_depth,
                        random_state=args.seed,
                        n_jobs=-1,
                    )
                    model_name = "RandomForest"

                model.fit(split.X_train, split.y_train)
                y_pred = model.predict(split.X_val)

                figures_dir = Path(args.figures_dir)
                ensure_dir(figures_dir)
                out_path = figures_dir / f"pred_vs_true_rul_{ds}_{mk}.png"
                plot_pred_vs_true(
                    y_true=split.y_val.to_numpy(),
                    y_pred=y_pred,
                    out_path=out_path,
                    title=f"Predicted vs True RUL ({model_name}) - {ds}",
                )
                info(f"  -> wrote plot {out_path}")

    df_metrics = pd.DataFrame(results)
    out_metrics = Path(args.out_metrics)
    out_metrics.parent.mkdir(parents=True, exist_ok=True)
    df_metrics.to_csv(out_metrics, index=False)
    info(f"Wrote metrics CSV: {out_metrics}")


if __name__ == "__main__":
    main()
