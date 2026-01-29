-- Q1: Dataset + split summary
SELECT
  dataset,
  split,
  COUNT(*) AS n_rows,
  COUNT(DISTINCT unit_id) AS n_engines,
  MIN(cycle) AS min_cycle,
  MAX(cycle) AS max_cycle
FROM measurements
GROUP BY dataset, split
ORDER BY dataset, split;

-- Q2: Train RUL distribution summary
SELECT
  dataset,
  COUNT(*) AS n_rows,
  MIN(rul) AS min_rul,
  PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY rul) AS p25,
  PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY rul) AS median,
  PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY rul) AS p75,
  MAX(rul) AS max_rul
FROM measurements
WHERE split = 'train' AND rul IS NOT NULL
GROUP BY dataset
ORDER BY dataset;

-- Q3: Lifecycle length per engine (train)
SELECT
  dataset,
  unit_id,
  MAX(cycle) AS total_cycles
FROM measurements
WHERE split = 'train'
GROUP BY dataset, unit_id
ORDER BY dataset, unit_id;
