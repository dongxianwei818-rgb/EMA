-- 将所有 *_ms 毫秒字段迁移为 DATETIME（DEFAULT CURRENT_TIMESTAMP）

-- consent_records
ALTER TABLE `consent_records` ADD COLUMN `client_at` DATETIME NULL AFTER `action`;
UPDATE `consent_records` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `consent_records` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `consent_records` DROP COLUMN `client_at_ms`;
ALTER TABLE `consent_records` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- consent_authorization_logs
ALTER TABLE `consent_authorization_logs` ADD COLUMN `client_at` DATETIME NULL AFTER `event_info`;
UPDATE `consent_authorization_logs` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `consent_authorization_logs` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `consent_authorization_logs` DROP COLUMN `client_at_ms`;
ALTER TABLE `consent_authorization_logs` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- submissions
ALTER TABLE `submissions` ADD COLUMN `client_at` DATETIME NULL AFTER `payload`;
UPDATE `submissions` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `submissions` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `submissions` DROP INDEX `uk_submission`;
ALTER TABLE `submissions` DROP COLUMN `client_at_ms`;
ALTER TABLE `submissions` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `submissions` ADD UNIQUE KEY `uk_submission` (`user_id`, `submission_type`, `task_date`, `session_id`, `client_at`);

-- ema_questions
ALTER TABLE `ema_questions` ADD COLUMN `answered_at` DATETIME NULL AFTER `task_date`;
UPDATE `ema_questions` SET `answered_at` = FROM_UNIXTIME(`answered_at_ms` / 1000) WHERE `answered_at_ms` IS NOT NULL;
UPDATE `ema_questions` SET `answered_at` = CURRENT_TIMESTAMP WHERE `answered_at` IS NULL;
ALTER TABLE `ema_questions` DROP INDEX `idx_ema_question_user_time`;
ALTER TABLE `ema_questions` DROP COLUMN `answered_at_ms`;
ALTER TABLE `ema_questions` MODIFY `answered_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `ema_questions` ADD KEY `idx_ema_question_user_time` (`user_id`, `answered_at`);

-- ema_diary
ALTER TABLE `ema_diary` ADD COLUMN `written_at` DATETIME NULL AFTER `task_date`;
UPDATE `ema_diary` SET `written_at` = FROM_UNIXTIME(`written_at_ms` / 1000) WHERE `written_at_ms` IS NOT NULL;
UPDATE `ema_diary` SET `written_at` = CURRENT_TIMESTAMP WHERE `written_at` IS NULL;
ALTER TABLE `ema_diary` DROP INDEX `idx_ema_diary_user_time`;
ALTER TABLE `ema_diary` DROP COLUMN `written_at_ms`;
ALTER TABLE `ema_diary` MODIFY `written_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `ema_diary` ADD KEY `idx_ema_diary_user_time` (`user_id`, `written_at`);

-- ema_voice
ALTER TABLE `ema_voice` ADD COLUMN `recorded_at` DATETIME NULL AFTER `task_date`;
UPDATE `ema_voice` SET `recorded_at` = FROM_UNIXTIME(`recorded_at_ms` / 1000) WHERE `recorded_at_ms` IS NOT NULL;
UPDATE `ema_voice` SET `recorded_at` = CURRENT_TIMESTAMP WHERE `recorded_at` IS NULL;
ALTER TABLE `ema_voice` DROP INDEX `idx_ema_voice_user_time`;
ALTER TABLE `ema_voice` DROP COLUMN `recorded_at_ms`;
ALTER TABLE `ema_voice` MODIFY `recorded_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `ema_voice` ADD KEY `idx_ema_voice_user_time` (`user_id`, `recorded_at`);

-- ema_video
ALTER TABLE `ema_video` ADD COLUMN `recorded_at` DATETIME NULL AFTER `task_date`;
UPDATE `ema_video` SET `recorded_at` = FROM_UNIXTIME(`recorded_at_ms` / 1000) WHERE `recorded_at_ms` IS NOT NULL;
UPDATE `ema_video` SET `recorded_at` = CURRENT_TIMESTAMP WHERE `recorded_at` IS NULL;
ALTER TABLE `ema_video` DROP INDEX `idx_ema_video_user_time`;
ALTER TABLE `ema_video` DROP COLUMN `recorded_at_ms`;
ALTER TABLE `ema_video` MODIFY `recorded_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `ema_video` ADD KEY `idx_ema_video_user_time` (`user_id`, `recorded_at`);

-- daily_task_snapshots
ALTER TABLE `daily_task_snapshots` ADD COLUMN `updated_at` DATETIME NULL AFTER `tasks`;
UPDATE `daily_task_snapshots` SET `updated_at` = FROM_UNIXTIME(`updated_at_ms` / 1000) WHERE `updated_at_ms` IS NOT NULL;
UPDATE `daily_task_snapshots` SET `updated_at` = CURRENT_TIMESTAMP WHERE `updated_at` IS NULL;
ALTER TABLE `daily_task_snapshots` DROP COLUMN `updated_at_ms`;
ALTER TABLE `daily_task_snapshots` MODIFY `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- steps_records
ALTER TABLE `steps_records` ADD COLUMN `client_at` DATETIME NULL AFTER `steps`;
UPDATE `steps_records` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `steps_records` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `steps_records` DROP COLUMN `client_at_ms`;
ALTER TABLE `steps_records` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- ema_step
ALTER TABLE `ema_step` ADD COLUMN `recorded_at` DATETIME NULL AFTER `task_date`;
UPDATE `ema_step` SET `recorded_at` = FROM_UNIXTIME(`recorded_at_ms` / 1000) WHERE `recorded_at_ms` IS NOT NULL;
UPDATE `ema_step` SET `recorded_at` = CURRENT_TIMESTAMP WHERE `recorded_at` IS NULL;
ALTER TABLE `ema_step` DROP INDEX `idx_ema_step_user_time`;
ALTER TABLE `ema_step` DROP COLUMN `recorded_at_ms`;
ALTER TABLE `ema_step` MODIFY `recorded_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `ema_step` ADD KEY `idx_ema_step_user_time` (`user_id`, `recorded_at`);

-- skip_events
ALTER TABLE `skip_events` ADD COLUMN `client_at` DATETIME NULL AFTER `reason`;
UPDATE `skip_events` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `skip_events` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `skip_events` DROP INDEX `uk_skip_event`;
ALTER TABLE `skip_events` DROP COLUMN `client_at_ms`;
ALTER TABLE `skip_events` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `skip_events` ADD UNIQUE KEY `uk_skip_event` (`user_id`, `media_type`, `client_at`);

-- checkin_day_states
ALTER TABLE `checkin_day_states` ADD COLUMN `updated_at` DATETIME NULL AFTER `state_data`;
UPDATE `checkin_day_states` SET `updated_at` = FROM_UNIXTIME(`updated_at_ms` / 1000) WHERE `updated_at_ms` IS NOT NULL;
UPDATE `checkin_day_states` SET `updated_at` = CURRENT_TIMESTAMP WHERE `updated_at` IS NULL;
ALTER TABLE `checkin_day_states` DROP COLUMN `updated_at_ms`;
ALTER TABLE `checkin_day_states` MODIFY `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- checkin_sessions
ALTER TABLE `checkin_sessions` ADD COLUMN `started_at` DATETIME NULL AFTER `session_id`;
ALTER TABLE `checkin_sessions` ADD COLUMN `completed_at` DATETIME NULL AFTER `started_at`;
UPDATE `checkin_sessions` SET `started_at` = FROM_UNIXTIME(`started_at_ms` / 1000) WHERE `started_at_ms` IS NOT NULL;
UPDATE `checkin_sessions` SET `started_at` = CURRENT_TIMESTAMP WHERE `started_at` IS NULL;
UPDATE `checkin_sessions` SET `completed_at` = FROM_UNIXTIME(`completed_at_ms` / 1000) WHERE `completed_at_ms` IS NOT NULL;
ALTER TABLE `checkin_sessions` DROP COLUMN `started_at_ms`;
ALTER TABLE `checkin_sessions` DROP COLUMN `completed_at_ms`;
ALTER TABLE `checkin_sessions` MODIFY `started_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- video_done_events
ALTER TABLE `video_done_events` ADD COLUMN `client_at` DATETIME NULL AFTER `user_id`;
UPDATE `video_done_events` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `video_done_events` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `video_done_events` DROP COLUMN `client_at_ms`;
ALTER TABLE `video_done_events` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- behavior_logs
ALTER TABLE `behavior_logs` ADD COLUMN `client_at` DATETIME NULL AFTER `hour`;
UPDATE `behavior_logs` SET `client_at` = FROM_UNIXTIME(`client_at_ms` / 1000) WHERE `client_at_ms` IS NOT NULL;
UPDATE `behavior_logs` SET `client_at` = CURRENT_TIMESTAMP WHERE `client_at` IS NULL;
ALTER TABLE `behavior_logs` DROP INDEX `uk_behavior_log`;
ALTER TABLE `behavior_logs` DROP COLUMN `client_at_ms`;
ALTER TABLE `behavior_logs` MODIFY `client_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE `behavior_logs` ADD UNIQUE KEY `uk_behavior_log` (`user_id`, `module`, `action`, `client_at`);

-- behavior_meta
ALTER TABLE `behavior_meta` ADD COLUMN `updated_at` DATETIME NULL AFTER `meta_data`;
UPDATE `behavior_meta` SET `updated_at` = FROM_UNIXTIME(`updated_at_ms` / 1000) WHERE `updated_at_ms` IS NOT NULL;
UPDATE `behavior_meta` SET `updated_at` = CURRENT_TIMESTAMP WHERE `updated_at` IS NULL;
ALTER TABLE `behavior_meta` DROP COLUMN `updated_at_ms`;
ALTER TABLE `behavior_meta` MODIFY `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- behavior_features
ALTER TABLE `behavior_features` ADD COLUMN `computed_at` DATETIME NULL AFTER `features`;
UPDATE `behavior_features` SET `computed_at` = FROM_UNIXTIME(`computed_at_ms` / 1000) WHERE `computed_at_ms` IS NOT NULL;
ALTER TABLE `behavior_features` DROP COLUMN `computed_at_ms`;

-- risk_snapshots
ALTER TABLE `risk_snapshots` ADD COLUMN `computed_at` DATETIME NULL AFTER `result_data`;
UPDATE `risk_snapshots` SET `computed_at` = FROM_UNIXTIME(`computed_at_ms` / 1000) WHERE `computed_at_ms` IS NOT NULL;
UPDATE `risk_snapshots` SET `computed_at` = CURRENT_TIMESTAMP WHERE `computed_at` IS NULL;
ALTER TABLE `risk_snapshots` DROP COLUMN `computed_at_ms`;
ALTER TABLE `risk_snapshots` MODIFY `computed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- referral_records
ALTER TABLE `referral_records` ADD COLUMN `referred_at` DATETIME NULL AFTER `note`;
UPDATE `referral_records` SET `referred_at` = FROM_UNIXTIME(`referred_at_ms` / 1000) WHERE `referred_at_ms` IS NOT NULL;
UPDATE `referral_records` SET `referred_at` = CURRENT_TIMESTAMP WHERE `referred_at` IS NULL;
ALTER TABLE `referral_records` DROP COLUMN `referred_at_ms`;
ALTER TABLE `referral_records` MODIFY `referred_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
