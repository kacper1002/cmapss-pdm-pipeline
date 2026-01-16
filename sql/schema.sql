-- Clean up common typos from earlier experiments too
DROP TABLE IF EXISTS measurments;

DROP TABLE IF EXISTS measurements;
DROP TABLE IF EXISTS engines;

CREATE TABLE engines (
  dataset TEXT NOT NULL,
  split   TEXT NOT NULL CHECK (split IN ('train', 'test')),
  unit_id INTEGER NOT NULL,
  PRIMARY KEY (dataset, split, unit_id)
);

CREATE TABLE measurements (
  dataset      TEXT NOT NULL,
  split        TEXT NOT NULL CHECK (split IN ('train', 'test')),
  unit_id      INTEGER NOT NULL,
  cycle        INTEGER NOT NULL,

  op_setting_1 DOUBLE PRECISION,
  op_setting_2 DOUBLE PRECISION,

  sensor_2     DOUBLE PRECISION,
  sensor_3     DOUBLE PRECISION,
  sensor_4     DOUBLE PRECISION,
  sensor_6     DOUBLE PRECISION,
  sensor_7     DOUBLE PRECISION,
  sensor_8     DOUBLE PRECISION,
  sensor_9     DOUBLE PRECISION,
  sensor_11    DOUBLE PRECISION,
  sensor_12    DOUBLE PRECISION,
  sensor_13    DOUBLE PRECISION,
  sensor_14    DOUBLE PRECISION,
  sensor_15    DOUBLE PRECISION,
  sensor_17    DOUBLE PRECISION,
  sensor_20    DOUBLE PRECISION,
  sensor_21    DOUBLE PRECISION,

  rul          INTEGER,

  PRIMARY KEY (dataset, split, unit_id, cycle),
  FOREIGN KEY (dataset, split, unit_id) REFERENCES engines(dataset, split, unit_id)
);

CREATE INDEX idx_measurements_unit_cycle
  ON measurements(dataset, split, unit_id, cycle);
