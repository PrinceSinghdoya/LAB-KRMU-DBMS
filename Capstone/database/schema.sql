-- =====================================================================
-- Phase 1 - Database schema (MySQL 8.0+)
-- Payroll & Attendance Management System
--
-- This file is the single source of truth for the schema used in
-- Phases 2, 3, 4 and 5. Later phases add routines, triggers, indexes,
-- reports and data but do not change the table structures below.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS payroll_attendance_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE payroll_attendance_db;

SET FOREIGN_KEY_CHECKS = 0;

DROP TRIGGER IF EXISTS trg_salary_before_insert;
DROP TRIGGER IF EXISTS trg_salary_before_update;
DROP TRIGGER IF EXISTS trg_attendance_before_insert;
DROP TRIGGER IF EXISTS trg_attendance_before_update;
DROP TRIGGER IF EXISTS trg_leave_before_insert;
DROP TRIGGER IF EXISTS trg_leave_before_update;
DROP TRIGGER IF EXISTS trg_payroll_before_insert;
DROP TRIGGER IF EXISTS trg_payroll_before_update;

DROP PROCEDURE IF EXISTS sp_CalculatePayroll;
DROP PROCEDURE IF EXISTS sp_GenerateMonthlyPayroll;
DROP PROCEDURE IF EXISTS sp_ApproveLeave;
DROP PROCEDURE IF EXISTS sp_RejectLeave;
DROP FUNCTION IF EXISTS fn_CalculateTax;
DROP FUNCTION IF EXISTS fn_CalculateGrossSalary;
DROP FUNCTION IF EXISTS fn_CalculateNetSalary;

DROP TABLE IF EXISTS Audit_Log;
DROP TABLE IF EXISTS Payroll;
DROP TABLE IF EXISTS `Leave`;
DROP TABLE IF EXISTS Attendance;
DROP TABLE IF EXISTS Salary;
DROP TABLE IF EXISTS Users;
DROP TABLE IF EXISTS Tax_Config;
DROP TABLE IF EXISTS Employee;

SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- CORE ENTITY 1: Employee
-- One row per employee. All personal, attendance, leave, salary and
-- payroll records hang off this entity (1 : N in every case).
-- ---------------------------------------------------------------------
CREATE TABLE Employee (
    employee_id        INT AUTO_INCREMENT PRIMARY KEY,
    employee_name      VARCHAR(100)  NOT NULL,
    email              VARCHAR(120)  NOT NULL,
    phone              VARCHAR(20)   NULL,
    department         VARCHAR(60)   NOT NULL,
    designation        VARCHAR(80)   NOT NULL,
    joining_date       DATE          NOT NULL,
    employment_status  ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    created_at         DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_employee_email UNIQUE (email),
    CONSTRAINT ck_employee_name  CHECK (CHAR_LENGTH(TRIM(employee_name)) > 0),
    CONSTRAINT ck_employee_email CHECK (email LIKE '%@%.%')
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- CORE ENTITY 2: Attendance
-- One row per employee per calendar date. The UNIQUE key enforces the
-- business rule "one attendance record per employee per day".
-- ---------------------------------------------------------------------
CREATE TABLE Attendance (
    attendance_id   INT AUTO_INCREMENT PRIMARY KEY,
    employee_id     INT NOT NULL,
    attendance_date DATE NOT NULL,
    check_in        TIME NULL,
    check_out       TIME NULL,
    status          ENUM('Present', 'Absent', 'Leave', 'HalfDay') NOT NULL DEFAULT 'Present',
    late_minutes    INT NOT NULL DEFAULT 0,
    remarks         VARCHAR(200) NULL,
    CONSTRAINT fk_attendance_employee FOREIGN KEY (employee_id)
        REFERENCES Employee(employee_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_attendance_employee_date UNIQUE (employee_id, attendance_date),
    CONSTRAINT ck_attendance_late CHECK (late_minutes >= 0 AND late_minutes <= 1440),
    CONSTRAINT ck_attendance_times CHECK (
        (check_in IS NULL AND check_out IS NULL) OR
        (check_in IS NOT NULL AND check_out IS NOT NULL AND check_out >= check_in)
    ),
    CONSTRAINT ck_attendance_present CHECK (
        status IN ('Absent', 'Leave') OR check_in IS NOT NULL
    )
) ENGINE=InnoDB;
-- Performance indexes are created separately in indexes.sql so that the
-- before/after EXPLAIN demonstration in query_optimization.md is genuine.

-- ---------------------------------------------------------------------
-- CORE ENTITY 3: Leave
-- A leave application belongs to exactly one employee. Approved leaves
-- are checked for date overlap by a trigger.
-- ---------------------------------------------------------------------
CREATE TABLE `Leave` (
    leave_id     INT AUTO_INCREMENT PRIMARY KEY,
    employee_id  INT NOT NULL,
    start_date   DATE NOT NULL,
    end_date     DATE NOT NULL,
    leave_type   ENUM('Casual', 'Sick', 'Earned', 'Unpaid') NOT NULL DEFAULT 'Casual',
    leave_status ENUM('Pending', 'Approved', 'Rejected') NOT NULL DEFAULT 'Pending',
    reason       VARCHAR(500) NOT NULL,
    applied_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    decided_at   DATETIME NULL,
    decided_by   INT NULL,
    CONSTRAINT fk_leave_employee FOREIGN KEY (employee_id)
        REFERENCES Employee(employee_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_leave_dates CHECK (end_date >= start_date),
    CONSTRAINT ck_leave_reason CHECK (CHAR_LENGTH(TRIM(reason)) > 0)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- CORE ENTITY 4: Salary
-- Salary history: an employee may have several salary structures over
-- time. Only one structure should be effective on any given date.
-- ---------------------------------------------------------------------
CREATE TABLE Salary (
    salary_id      INT AUTO_INCREMENT PRIMARY KEY,
    employee_id    INT NOT NULL,
    basic_salary   DECIMAL(12,2) NOT NULL,
    allowances     DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    deductions     DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    effective_from DATE NOT NULL,
    effective_to   DATE NULL,
    CONSTRAINT fk_salary_employee FOREIGN KEY (employee_id)
        REFERENCES Employee(employee_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_salary_employee_effective UNIQUE (employee_id, effective_from),
    CONSTRAINT ck_salary_nonnegative CHECK (
        basic_salary > 0 AND allowances >= 0 AND deductions >= 0
    ),
    CONSTRAINT ck_salary_period CHECK (
        effective_to IS NULL OR effective_to >= effective_from
    )
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- CORE ENTITY 5: Payroll
-- One row per employee per month/year. The monetary values are a
-- deliberate historical snapshot of the calculation at generation time
-- (Salary rows can change later), so they are stored rather than
-- recomputed on every report.
-- ---------------------------------------------------------------------
CREATE TABLE Payroll (
    payroll_id      INT AUTO_INCREMENT PRIMARY KEY,
    employee_id     INT NOT NULL,
    salary_id       INT NOT NULL,
    month           TINYINT UNSIGNED NOT NULL,
    year            SMALLINT UNSIGNED NOT NULL,
    gross_salary    DECIMAL(12,2) NOT NULL,
    tax_amount      DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    total_deductions DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    net_salary      DECIMAL(12,2) NOT NULL,
    payment_status  ENUM('Pending', 'Paid') NOT NULL DEFAULT 'Pending',
    generated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payroll_employee FOREIGN KEY (employee_id)
        REFERENCES Employee(employee_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_payroll_salary FOREIGN KEY (salary_id)
        REFERENCES Salary(salary_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_payroll_employee_period UNIQUE (employee_id, year, month),
    CONSTRAINT ck_payroll_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT ck_payroll_year CHECK (year BETWEEN 2000 AND 2100),
    CONSTRAINT ck_payroll_amounts CHECK (
        gross_salary >= 0 AND tax_amount >= 0 AND
        total_deductions >= 0 AND net_salary >= 0
    )
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- SUPPORTING TABLE: Tax_Config
-- Configurable, educational tax parameters. NOT statutory tax advice.
-- ---------------------------------------------------------------------
CREATE TABLE Tax_Config (
    config_id TINYINT UNSIGNED PRIMARY KEY,
    standard_deduction_percent DECIMAL(5,2) NOT NULL DEFAULT 10.00,
    tax_free_limit DECIMAL(12,2) NOT NULL DEFAULT 50000.00,
    tax_rate_percent DECIMAL(5,2) NOT NULL DEFAULT 10.00,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT ck_tax_config CHECK (
        config_id = 1 AND
        standard_deduction_percent BETWEEN 0 AND 100 AND
        tax_rate_percent BETWEEN 0 AND 100 AND
        tax_free_limit >= 0
    )
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- SUPPORTING TABLE: Users
-- Authentication credentials. Passwords are Werkzeug PBKDF2-HMAC-SHA256
-- hashes; plaintext passwords are never stored.
-- ---------------------------------------------------------------------
CREATE TABLE Users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    employee_id   INT NOT NULL,
    username      VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('HR', 'Employee') NOT NULL DEFAULT 'Employee',
    is_active     TINYINT(1) NOT NULL DEFAULT 1,
    last_login    DATETIME NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_users_employee FOREIGN KEY (employee_id)
        REFERENCES Employee(employee_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_users_username UNIQUE (username),
    CONSTRAINT uq_users_employee UNIQUE (employee_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- SUPPORTING TABLE: Audit_Log
-- Records privileged actions (login, employee changes, leave decisions,
-- payroll generation) for accountability.
-- ---------------------------------------------------------------------
CREATE TABLE Audit_Log (
    log_id      BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NULL,
    action      VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id   INT NULL,
    details     VARCHAR(500) NULL,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_user FOREIGN KEY (user_id)
        REFERENCES Users(user_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- Leave.decided_by now becomes a real foreign key to Users.
ALTER TABLE `Leave`
    ADD CONSTRAINT fk_leave_decided_by FOREIGN KEY (decided_by)
    REFERENCES Users(user_id) ON DELETE SET NULL ON UPDATE CASCADE;

-- Default educational tax configuration.
INSERT INTO Tax_Config (config_id, standard_deduction_percent, tax_free_limit, tax_rate_percent)
VALUES (1, 10.00, 50000.00, 10.00)
ON DUPLICATE KEY UPDATE config_id = config_id;
