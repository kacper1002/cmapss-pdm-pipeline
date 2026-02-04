from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .db import get_engine, load_env, test_connection
from .features import fetch_train_rows, split_by_engine
from .plotting import ensure_dir, save_fig
from .utils import info


def plot_pred_vs_true(y_true: np.ndarray, y_pred: np.ndarray, out_path: Path, title: str) -> None:
    """
    Save a scatter plot of predicted vs true RUL.

    Parameters
    -----------
    y_true, y_pred: nd.array
        True and predicted values.
    out_path: Path
        Where to save the plot
    title: str
        Plot title.
    
    Returns
    ------------
    None
    """
    fig = plt.figure()
    ax = fig.add_subplot(111)

    ax.scatter(y_true, y_pred, s=10)
    ax.set_title(title)
    ax.set_xlabel('True RUL')
    ax.set_ylabel('Predicted RUL')

    save_fig(fig, out_path)

def main() -> None:
    """
    Train simple baseline model of Ridge regression using data fetched from Postgres.

    Key points:
        - Uses split 'train' rows only (because RUL labels exist there)
        - Performs leakage safe split by unit_id (engine)
        - Standarizes features then trains Ridge
        - Reports MAE and RMSE on validation engines
        - Saves predicted vs true scatter plot

    Returns
    ---------
    None
    """
    parser = argparse.ArgumentParser(description='Train baseline RUL model from provided Postgres data.')
    parser.add_argument('--dataset', default='FD001')
    parser.add_argument('--val-frac', type=float, default=0.2)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--alpha', type=float, default=1.0, help='Ridge regularization strength.')
    parser.add_argument('--figures-dir', default='figures')
    args = parser.parse_args()

    load_env('.env')
    engine = get_engine()
    test_connection(engine)

    df = fetch_train_rows(engine, dataset=args.dataset)
    split = split_by_engine(df, val_frac=args.val_frac, seed=args.seed)

    model = Pipeline(
        steps=[
            ('scaler', StandardScaler()),
            ('ridge', Ridge(alpha=args.alpha, random_state=args.seed)),
        ]
    )

    info('Training Ridge model....')
    model.fit(split.X_train, split.y_train)

    info('Evaluating on validation engines.....')
    y_pred = model.predict(split.X_val)

    mae = mean_absolute_error(split.y_val, y_pred)
    rmse = np.sqrt(root_mean_squared_error(split.y_val, y_pred))


    info(f'VAL MAE: {mae: .3f}')
    info(f'VAL RMSE: {rmse: .3f}')

    figures_dir = Path(args.figures_dir)
    ensure_dir(figures_dir)
    out_path = figures_dir / f'pred_vs_true_rul_{args.dataset}.png'

    
    plot_pred_vs_true(
        y_true=split.y_val.to_numpy(),
        y_pred=y_pred,
        out_path=out_path,
        title=f'Predicted vs True RUL (Ridge) - {args.dataset}',
    )
    info(f'Wrote {out_path}')

if __name__ == '__main__':
    main()