-- Drop & recreate for repeatable runs
DROP TABLE IF EXISTS measurments;
DROP TABLE IF EXISTS engines;

CREATE TABLE engines (
    dataset TEXT NOT NULL,
    unit_id INTEGER NOT NULL,
    PRIMARY KEY (dataset, unit_id)
);

CREATE TABLE measurments(
    dataset TEXT NOT NULL,
    unit_id INTEGER NOT NULL,
    cycle INTEGER NOT NULL,

    -- Operating settings
    op_settings_1 DOUBLE PRECISION,
    op_settings_2 DOUBLE PRECISION,

    -- Sensors (Only ones that remain after transform)
    sensor_2 DOUBLE PRECISION,
    sensor_4 DOUBLE PRECISION,
    sensor_6 DOUBLE PRECISION,
    sensor_7 DOUBLE PRECISION,
    sensor_8 DOUBLE PRECISION,
    sensor_9 DOUBLE PRECISION,
    sensor_11 DOUBLE PRECISION,
    sensor_12 DOUBLE PRECISION,
    sensor_13 DOUBLE PRECISION,
    sensor_14 DOUBLE PRECISION,
    sensor_15 DOUBLE PRECISION,
    sensor_17 DOUBLE PRECISION,
    sensor_20 DOUBLE PRECISION,
    sensor_21 DOUBLE PRECISION,

    -- Label (only for train rows; NULL for test)
    rul INTEGER,

    PRIMARY KEY (dataset, unit_id, cycle),
    FOREIGN KEY (dataset, unit_id) REFERENCES engines(dataset, unit_id)
);

CREATE INDEX idx_measurments_unit_cycle ON measurments(dataset, unit_id, cycle);