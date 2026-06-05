-- 为 user_login_logs 增加 logout_at（已有库执行）
USE `ema`;

ALTER TABLE `user_login_logs`
  ADD COLUMN `logout_at` DATETIME NULL COMMENT '登出时间（小程序进入后台时写入）' AFTER `logged_at`;
