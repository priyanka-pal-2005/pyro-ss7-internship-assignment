-- =====================================================================
-- Pyro Internship Assignment - Part C (MySQL 8)
-- Author: Priyanka Pal
-- Conventions used throughout:
--   * "Delivered" row  = DLR_STATUS = 'DELIVERED' (MDT is then the delivery time).
--   * A TIMSI counts as delivered if it has at least one delivered row.
--   * Delivery time    = first CDT of the TIMSI -> LAST MDT among its delivered rows.
--   * Slots are lower-inclusive / upper-exclusive: [0,5) [5,10) [10,15) [15,60) [60,inf)
--     so exactly 5:00 falls in "5-10 min".
-- =====================================================================

-- ---------------------------------------------------------------------
-- Q8. Create the table and load the sample data
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS OTA_REPORT;

CREATE TABLE OTA_REPORT (
    TIMSI       VARCHAR(15)       NOT NULL,   -- VARCHAR: leading zeros must be kept
    MSG_SEQ     SMALLINT UNSIGNED NOT NULL,
    CDT         DATETIME          NOT NULL,   -- OTA command created
    MDT         DATETIME          NULL,       -- final status received (NULL = none)
    DLR_STATUS  ENUM('DELIVERED','FAILED') NOT NULL,
    PRIMARY KEY (TIMSI, MSG_SEQ),
    INDEX idx_cdt (CDT),
    CONSTRAINT chk_mdt_after_cdt CHECK (MDT IS NULL OR MDT >= CDT),
    CONSTRAINT chk_delivered_has_mdt CHECK (DLR_STATUS <> 'DELIVERED' OR MDT IS NOT NULL)
) ENGINE = InnoDB;

INSERT INTO OTA_REPORT (TIMSI, MSG_SEQ, CDT, MDT, DLR_STATUS) VALUES
('001010000000001', 1, '2026-11-01 10:00:00', '2026-11-01 10:00:40', 'DELIVERED'),
('001010000000001', 2, '2026-11-01 10:00:05', '2026-11-01 10:01:30', 'DELIVERED'),
('001010000000002', 1, '2026-11-01 10:02:00', '2026-11-01 10:04:10', 'DELIVERED'),
('001010000000002', 2, '2026-11-01 10:02:10', '2026-11-01 10:06:20', 'DELIVERED'),
('001010000000003', 1, '2026-11-01 10:05:00', '2026-11-01 10:07:00', 'DELIVERED'),
('001010000000003', 2, '2026-11-01 10:05:30', '2026-11-01 10:12:45', 'DELIVERED'),
('001010000000004', 1, '2026-11-01 10:10:00', '2026-11-01 10:22:10', 'DELIVERED'),
('001010000000005', 1, '2026-11-01 10:15:00', '2026-11-01 10:20:00', 'DELIVERED'),
('001010000000005', 2, '2026-11-01 10:15:20', '2026-11-01 10:48:30', 'DELIVERED'),
('001010000000006', 1, '2026-11-01 10:20:00', '2026-11-01 12:05:00', 'DELIVERED'),
('001010000000007', 1, '2026-11-01 10:30:00', '2026-11-01 10:33:00', 'DELIVERED'),
('001010000000008', 1, '2026-11-01 10:40:00', NULL,                  'FAILED');

-- Alternative for the real CSV (empty MDT becomes NULL):
-- LOAD DATA LOCAL INFILE 'ota_report_sample.csv'
-- INTO TABLE OTA_REPORT
-- FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES
-- (TIMSI, MSG_SEQ, CDT, @mdt, DLR_STATUS)
-- SET MDT = NULLIF(@mdt, '');

-- ---------------------------------------------------------------------
-- Q9. Delivery time per TIMSI (first CDT -> last delivered MDT)
-- ---------------------------------------------------------------------
SELECT
    TIMSI,
    MIN(CDT)                                                    AS first_cdt,
    MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END)        AS last_mdt,
    TIMESTAMPDIFF(SECOND, MIN(CDT),
        MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END))   AS delivery_seconds,
    ROUND(TIMESTAMPDIFF(SECOND, MIN(CDT),
        MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END)) / 60, 2) AS delivery_minutes
FROM OTA_REPORT
GROUP BY TIMSI
ORDER BY TIMSI;
-- TIMSI 001010000000008 shows NULLs because it never got a delivered status.

-- ---------------------------------------------------------------------
-- Q10. Slot distribution: count, percentage, cumulative percentage
-- ---------------------------------------------------------------------
WITH per_timsi AS (
    SELECT
        TIMSI,
        TIMESTAMPDIFF(SECOND, MIN(CDT),
            MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END)) AS delivery_seconds
    FROM OTA_REPORT
    GROUP BY TIMSI
    HAVING MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END) IS NOT NULL
),
slots (slot_no, slot_label) AS (            -- fixed list so empty slots still appear
    SELECT 1, '0-5 min'    UNION ALL
    SELECT 2, '5-10 min'   UNION ALL
    SELECT 3, '10-15 min'  UNION ALL
    SELECT 4, '15-60 min'  UNION ALL
    SELECT 5, 'over 60 min'
),
assigned AS (
    SELECT
        CASE
            WHEN delivery_seconds <  300  THEN 1
            WHEN delivery_seconds <  600  THEN 2
            WHEN delivery_seconds <  900  THEN 3
            WHEN delivery_seconds < 3600  THEN 4
            ELSE 5
        END AS slot_no
    FROM per_timsi
),
counts AS (
    SELECT s.slot_no, s.slot_label, COUNT(a.slot_no) AS timsi_count
    FROM slots s
    LEFT JOIN assigned a ON a.slot_no = s.slot_no
    GROUP BY s.slot_no, s.slot_label
)
SELECT
    slot_label                                                        AS slot,
    timsi_count,
    ROUND(100 * timsi_count / NULLIF(SUM(timsi_count) OVER (), 0), 2) AS pct,
    ROUND(100 * SUM(timsi_count) OVER (ORDER BY slot_no)
              / NULLIF(SUM(timsi_count) OVER (), 0), 2)               AS cumulative_pct
FROM counts
ORDER BY slot_no;

-- ---------------------------------------------------------------------
-- Q11. TIMSIs that were never delivered
-- ---------------------------------------------------------------------
SELECT
    TIMSI,
    COUNT(*)                          AS messages_sent,
    MIN(CDT)                          AS first_cdt,
    GROUP_CONCAT(DISTINCT DLR_STATUS) AS statuses
FROM OTA_REPORT
GROUP BY TIMSI
HAVING SUM(DLR_STATUS = 'DELIVERED' AND MDT IS NOT NULL) = 0
ORDER BY TIMSI;

-- ---------------------------------------------------------------------
-- Q12. Why TIMESTAMPDIFF(SECOND, ...) and not (MINUTE, ...)  -> see report.
-- ---------------------------------------------------------------------
-- TIMESTAMPDIFF(MINUTE, ...) returns only COMPLETE minutes (it truncates), so
-- 90 s becomes 1 and 59 s becomes 0. Seconds keep full precision; divide by 60
-- only for display.
