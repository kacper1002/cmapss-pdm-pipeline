from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

def ensure_dir(path: Path) -> None:
    """
    Create directory if it does not exist.

    Parameters
    ----------
    path: Path
        Directory path to create.

    Returns
    -------
    None
    """
    path.mkdir(parents=True, exist_ok=True)


def save_fig(fig, out_path: Path) -> None:
    """
    Save a matplotlib figure to disk consistent settings.
    
    Parameters
    -----------
    fig:
        Matplotlib figure object.
    out_path:
        Output file path.

    Returns
    ---------
    None
    """

    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)

def plot_measurement_counts_by_split(counts_csv: Path, out_dir: Path) -> Path:
    """
    Plot bar char of measurment counts per split (train/test).

    Expects a CSV with columns including: dataset

    Parameters
    ---------
    counts_csv: Path
        Path to query output CSV (dataset / split summary)
    out_dir: Path
        Directory to write the output figure

    Returns
    --------
    Path
        Path to saved figure.
    """

    df = pd.read_csv(counts_csv)
    fig = plt.figure()
    ax = fig.add_subplot(111)

    ax.bar(df['split'], df['n_rows'])
    ax.set_title('Row counts by split')
    ax.set_xlabel('Split')
    ax.set_ylabel('n_rows')

    out_path = out_dir / 'counts_rows_by_split.png'
    save_fig(fig,out_path)
    return out_path


def plot_engine_total_cycles_hist(lifetime_csv: Path, out_dir: Path, bins: int = 20) -> Path:
    """
    Plot histogram of engine lifetimes (total cycles) in training set.
    
    Expects a CSV with columns including: dataset, unit_id, total_cycles.

    Parameters
    -----------
    lifetime_csv: Path
        Path to query output CSV (lifecycle length per engine)
    out_dir: Path
        Directory to write the output figure.
    bins: int
        Number of histogram bins.

    Returns
    ----------
    Path
        Path to the saved figure.
    """

    df = pd.read_csv(lifetime_csv)

    fig = plt.figure()
    ax = fig.add_subplot(111)

    ax.hist(df['total_cycles'], bins=bins)
    ax.set_title('Engine lifetime distribution (train)')
    ax.set_xlabel('total_cycles')
    ax.set_ylabel('count of engines')
    
    out_path = out_dir / 'train_engine_lifetime_hist.png'
    save_fig(fig, out_path)
    return out_path


def plot_rul_hist_from_clean(train_clean_csv: Path, out_dir: Path, bins: int=50) -> Path:
    """
    Plot histogram of RUL values using cleaned training dataset.

    Using full row-level training data for a proper RUL distribution.

    Parameters
    -----------
    train_clean_csv: Path
        Path to cleaned training CSV (must include 'rul').
    out_dir: Path
        Directory to write the output figure.
    bins: int
        Number of histogram bins.

    Returns
    --------
    Path
        Path to the saved figure.
    """
    df = pd.read_csv(train_clean_csv)

    fig = plt.figure()
    ax = fig.add_subplot(111)

    ax.hist(df['rul'], bins = bins)
    ax.set_title('RUL distribution (train, row-level)')
    ax.set_xlabel('RUL')
    ax.set_ylabel('Count of rows')

    out_path = out_dir / 'train_rul_hist.png'
    save_fig(fig, out_path)
    return out_path


def plot_sensor_trend_normalized_life(
        train_clean_csv: Path,
        out_dir: Path,
        sensor_col: str,
        max_engines: int = 30,
) -> Path:
    """
    Plot a sesnor trend over normalized engine life for multiple engines.

    Each engine's cycle is normalized to [0,1] so engines of different lifetimes
    can be compared to the same x-axis.

    Plot strategy:
        - For each engine, compute life_frac = cycle / max_cycle(engine)
        - Plot sensor vs life_frac
        - Limit number of engines for readability

    Parameters
    -----------
    train_clean_csv: Path
        Path to cleaned training CSV.
    out_dir: Path
        Output directory for the plot.
    sensor_col: str
        Sensor column name (e.g. 'sensor_2')
    max_engines: int
        Maximum number of engines to overlay.

    Returns
    ----------
    Path 
        Path to saved figure.
    
    Raises
    --------
    ValueError
        If the requested sensor column does not exist
    """
    df = pd.read_csv(train_clean_csv)

    if sensor_col not in df.columns:
        raise ValueError(f'Column not found: {sensor_col}')
    
    # Compute per engine
    max_cycle = df.groupby('unit_id')['cycle'].max()
    df['life_frac'] = df['cycle'] / df['unit_id'].map(max_cycle)

    # Choose a subset of engines to keep plot readable
    engine_ids = sorted(df['unit_id'].unique().tolist())[:max_engines]

    fig = plt.figure()
    ax = fig.add_subplot(111)

    for uid in engine_ids:
        part = df[df['unit_id'] == uid].sort_values('life_frac')
        ax.plot(part['life_frac'], part[sensor_col], linewidth=1)

    ax.set_title(f'{sensor_col} vs normalized life (first {len(engine_ids)} engines)')
    ax.set_xlabel('life_frac (0 = start, 1 = end)')
    ax.set_ylabel(sensor_col)

    out_path = out_dir / f'{sensor_col}_normalized_life.png'
    save_fig(fig, out_path)
    return out_path

