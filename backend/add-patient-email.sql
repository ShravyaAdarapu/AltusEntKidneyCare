-- Run once in phpMyAdmin on an existing database, after taking a backup.
-- Existing appointments and enquiries are kept, with no email address.
-- Safe to run before the updated website is uploaded.
ALTER TABLE appointments ADD COLUMN email VARCHAR(254) NULL AFTER phone;
ALTER TABLE enquiries ADD COLUMN email VARCHAR(254) NULL AFTER phone;
