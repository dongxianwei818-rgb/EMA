-- baseline_profiles：completed_at_ms -> completed_at (DATETIME DEFAULT CURRENT_TIMESTAMP)

ALTER TABLE `baseline_profiles`
  ADD COLUMN `completed_at` DATETIME NULL COMMENT '完成时间' AFTER `self_harm`;

UPDATE `baseline_profiles`
SET `completed_at` = FROM_UNIXTIME(`completed_at_ms` / 1000)
WHERE `completed_at_ms` IS NOT NULL;

UPDATE `baseline_profiles`
SET `completed_at` = CURRENT_TIMESTAMP
WHERE `completed_at` IS NULL;

ALTER TABLE `baseline_profiles`
  DROP COLUMN `completed_at_ms`;

ALTER TABLE `baseline_profiles`
  MODIFY COLUMN `completed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '完成时间';
