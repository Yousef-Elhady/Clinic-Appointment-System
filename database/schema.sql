-- =========================================================
-- Clinic System - Database Schema
-- MySQL 8.0+
-- Creates the database structure only (no sample records).
-- =========================================================

CREATE DATABASE IF NOT EXISTS `clinic_system`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE `clinic_system`;

CREATE TABLE IF NOT EXISTS `appointments` (
  `appointment_id` int NOT NULL AUTO_INCREMENT,
  `patient_id` int NOT NULL,
  `doctor_id` int NOT NULL,
  `slot_id` int NOT NULL,
  `reason` varchar(255) DEFAULT NULL,
  `status` enum('CONFIRMED','CANCELLED','COMPLETED') NOT NULL DEFAULT 'CONFIRMED',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`appointment_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `doctors` (
  `doctor_id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `specialty` varchar(50) NOT NULL,
  `consultation_fee` decimal(10,2) NOT NULL,
  `room` varchar(20) DEFAULT NULL,
  PRIMARY KEY (`doctor_id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `insurance_plans` (
  `plan_code` varchar(20) NOT NULL,
  `plan_name` varchar(100) NOT NULL,
  `coverage_percent` decimal(5,2) NOT NULL,
  `max_coverage` decimal(10,2) NOT NULL,
  PRIMARY KEY (`plan_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `invoices` (
  `invoice_id` int NOT NULL AUTO_INCREMENT,
  `appointment_id` int NOT NULL,
  `patient_id` int NOT NULL,
  `consultation_fee` decimal(10,2) NOT NULL,
  `loyalty_discount` decimal(10,2) NOT NULL,
  `insurance_covered` decimal(10,2) NOT NULL,
  `booking_fee` decimal(10,2) NOT NULL,
  `total` decimal(10,2) NOT NULL,
  `status` enum('ISSUED','CANCELLED') NOT NULL DEFAULT 'ISSUED',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`invoice_id`),
  UNIQUE KEY `appointment_id` (`appointment_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `notification_log` (
  `notification_id` int NOT NULL AUTO_INCREMENT,
  `appointment_id` int NOT NULL,
  `patient_id` int NOT NULL,
  `channel` enum('EMAIL','SMS') NOT NULL,
  `type` varchar(30) NOT NULL,
  `message` text NOT NULL,
  `sent_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`notification_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `patients` (
  `patient_id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `email` varchar(100) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `insurance_plan_code` varchar(20) DEFAULT NULL,
  `completed_visits` int NOT NULL DEFAULT '0',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`patient_id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `slots` (
  `slot_id` int NOT NULL AUTO_INCREMENT,
  `doctor_id` int NOT NULL,
  `slot_date` date NOT NULL,
  `start_time` time NOT NULL,
  `status` enum('AVAILABLE','BOOKED') NOT NULL DEFAULT 'AVAILABLE',
  PRIMARY KEY (`slot_id`),
  UNIQUE KEY `doctor_id` (`doctor_id`,`slot_date`,`start_time`),
  CONSTRAINT `slots_ibfk_1` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`doctor_id`)
) ENGINE=InnoDB AUTO_INCREMENT=32 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Notes:
-- The exported database defines a foreign key only from slots.doctor_id
-- to doctors.doctor_id. Other *_id columns are NOT declared as foreign keys
-- in the supplied dump, so this file preserves the exported schema exactly.
