-- Run once in phpMyAdmin on an existing database, after taking a backup.
-- Existing appointments are kept and marked as in-clinic visits.
-- Safe to run before the updated website is uploaded.
ALTER TABLE appointments
  ADD COLUMN consultation_mode ENUM('clinic','online') NOT NULL DEFAULT 'clinic' AFTER visit_type,
  ADD COLUMN consultation_fee SMALLINT UNSIGNED NULL AFTER consultation_mode;
