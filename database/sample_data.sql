-- =========================================================
-- Clinic System - Sample / Initial Data
-- MySQL 8.0+
-- Run schema.sql before running this file.
-- =========================================================

USE `clinic_system`;

-- Doctors
INSERT INTO `doctors`
  (`doctor_id`, `name`, `specialty`, `consultation_fee`, `room`)
VALUES
  (1, 'Dr. Mona Khaled', 'Cardiology', 600.00, 'A-101'),
  (2, 'Dr. Hany Fawzy', 'ENT', 350.00, 'A-102'),
  (3, 'Dr. Salma Adel', 'Dermatology', 400.00, 'B-201'),
  (4, 'Dr. Omar Nabil', 'Pediatrics', 300.00, 'B-202'),
  (5, 'Dr. Laila Samir', 'Dentistry', 250.00, 'C-301');

-- Insurance Plans
INSERT INTO `insurance_plans`
  (`plan_code`, `plan_name`, `coverage_percent`, `max_coverage`)
VALUES
  ('BASIC', 'Basic Health', 50.00, 200.00),
  ('GOLD', 'Gold Care', 80.00, 500.00),
  ('STAFF', 'University Staff', 100.00, 300.00);

-- Available appointment slots
-- Doctors must be inserted before slots because slots.doctor_id
-- references doctors.doctor_id.
INSERT INTO `slots`
  (`slot_id`, `doctor_id`, `slot_date`, `start_time`, `status`)
VALUES
  (1, 1, '2026-12-28', '11:30:00', 'AVAILABLE'),
  (2, 1, '2026-12-28', '11:00:00', 'AVAILABLE'),
  (3, 1, '2026-12-27', '10:30:00', 'AVAILABLE'),
  (4, 1, '2026-12-27', '10:00:00', 'AVAILABLE'),
  (5, 2, '2026-12-28', '11:30:00', 'AVAILABLE'),
  (6, 2, '2026-12-28', '11:00:00', 'AVAILABLE'),
  (7, 2, '2026-12-27', '10:30:00', 'AVAILABLE'),
  (8, 2, '2026-12-27', '10:00:00', 'AVAILABLE'),
  (9, 3, '2026-12-28', '11:30:00', 'AVAILABLE'),
  (10, 3, '2026-12-28', '11:00:00', 'AVAILABLE'),
  (11, 3, '2026-12-27', '10:30:00', 'AVAILABLE'),
  (12, 3, '2026-12-27', '10:00:00', 'AVAILABLE'),
  (13, 4, '2026-12-28', '11:30:00', 'AVAILABLE'),
  (14, 4, '2026-12-28', '11:00:00', 'AVAILABLE'),
  (15, 4, '2026-12-27', '10:30:00', 'AVAILABLE'),
  (16, 4, '2026-12-27', '10:00:00', 'AVAILABLE'),
  (17, 5, '2026-12-28', '11:30:00', 'AVAILABLE'),
  (18, 5, '2026-12-28', '11:00:00', 'AVAILABLE'),
  (19, 5, '2026-12-27', '10:30:00', 'AVAILABLE'),
  (20, 5, '2026-12-27', '10:00:00', 'AVAILABLE');

-- The supplied export contained no sample rows for:
-- appointments, invoices, notification_log, or patients.
