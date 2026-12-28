-- Run once in phpMyAdmin on an existing database, after taking a backup.
-- Records when the clinic desk marked an appointment as paid.
-- Safe to run before the updated website is uploaded.
ALTER TABLE appointments ADD COLUMN payment_received_at DATETIME NULL AFTER consultation_fee;
