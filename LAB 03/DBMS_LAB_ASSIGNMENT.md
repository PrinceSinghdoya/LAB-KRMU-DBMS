# DBMS LAB ASSIGNMENT

**Name:** Prince\
**Roll. no:** 2501010187\
**Section:** C\
**Subject:** Database Management Systems (DBMS)\
**Database:** PostgreSQL\
**Language:** SQL / PLpgSQL

---

# 1\. Stored Procedures for Patient Registration and Treatment

**Difficulty:** Medium\
**Marks:** 5

### Aim

To create stored procedures for patient registration and entering treatment details along with prescription information.

### SQL Code

sql

```sql
-- Procedure to register a patient

CREATE OR REPLACE PROCEDURE register_patient(
    p_id INT,
    p_name VARCHAR,
    p_age INT,
    p_contact VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO patient (patient_id, name, age, contact)
    VALUES (p_id, p_name, p_age, p_contact);
END;
$$;


-- Procedure to enter treatment and prescription

CREATE OR REPLACE PROCEDURE enter_treatment(
    a_id INT,
    t_id INT,
    diag VARCHAR,
    t_date DATE,
    presc_id INT,
    med VARCHAR,
    dose VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO treatment (
        treatment_id,
        appointment_id,
        diagnosis,
        treatment_date
    )
    VALUES (
        t_id,
        a_id,
        diag,
        t_date
    );

    INSERT INTO prescription (
        prescription_id,
        treatment_id,
        medicine,
        dosage
    )
    VALUES (
        presc_id,
        t_id,
        med,
        dose
    );
END;
$$;


-- Calling the procedures

CALL register_patient(
    7,
    'Neha',
    38,
    '9990007777'
);

CALL enter_treatment(
    701,
    802,
    'Seasonal allergy',
    '2026-08-01',
    902,
    'Cetirizine',
    '10mg once daily'
);
```

### Expected Output

- Patient Neha is registered with patient ID 7.
- Treatment ID 802 is inserted for appointment 701.
- Prescription ID 902 is inserted for treatment 802.

---

# 2\. Cursor-Based Doctor Appointment Summary

**Difficulty:** Medium\
**Marks:** 5

### Aim

To create a function using an explicit cursor to retrieve all appointments belonging to a particular doctor.

The function returns patient name, appointment date, appointment status and diagnosis. If treatment does not exist, it displays `Not yet treated`.

### SQL Code

sql

```sql
CREATE OR REPLACE FUNCTION doctor_appointment_summary(doc_id INT)
RETURNS TABLE (
    patient_name VARCHAR,
    appt_date DATE,
    appt_status VARCHAR,
    diagnosis VARCHAR
)
LANGUAGE plpgsql
AS $$
DECLARE
    appt_cursor CURSOR FOR
        SELECT
            p.name,
            a.appointment_date,
            a.status,
            COALESCE(t.diagnosis, 'Not yet treated')
        FROM appointment a
        JOIN patient p
            ON a.patient_id = p.patient_id
        LEFT JOIN treatment t
            ON a.appointment_id = t.appointment_id
        WHERE a.doctor_id = doc_id;

    v_patient_name VARCHAR;
    v_appt_date DATE;
    v_appt_status VARCHAR;
    v_diagnosis VARCHAR;

BEGIN
    OPEN appt_cursor;

    LOOP
        FETCH appt_cursor
        INTO v_patient_name,
             v_appt_date,
             v_appt_status,
             v_diagnosis;

        EXIT WHEN NOT FOUND;

        patient_name := v_patient_name;
        appt_date := v_appt_date;
        appt_status := v_appt_status;
        diagnosis := v_diagnosis;

        RETURN NEXT;
    END LOOP;

    CLOSE appt_cursor;
END;
$$;


-- Testing the function

SELECT *
FROM doctor_appointment_summary(2)
ORDER BY appt_date;
```

### Expected Output

The function returns appointment details for doctor ID 2.

| Column | Description |
| --- | --- |
| patient\_name | Patient's name |
| appt\_date | Appointment date |
| appt\_status | Appointment status |
| diagnosis | Treatment diagnosis or Not yet treated |

### Cursor Operations Used

1. `OPEN` \- Opens the cursor.
2. `FETCH` \- Retrieves appointment records.
3. `LOOP` \- Iterates through the records.
4. `CLOSE` \- Closes the cursor.

---

# 3\. Status Change Audit Trigger

**Difficulty:** Medium\
**Marks:** 5

### Aim

To create a trigger that automatically records changes in appointment status in the `appointment_log` table.

### SQL Code

sql

```sql
-- Creating the trigger function

CREATE OR REPLACE FUNCTION log_status_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.status IS DISTINCT FROM NEW.status THEN

        INSERT INTO appointment_log (
            appointment_id,
            old_status,
            new_status,
            changed_at
        )
        VALUES (
            NEW.appointment_id,
            OLD.status,
            NEW.status,
            CURRENT_TIMESTAMP
        );

    END IF;

    RETURN NEW;
END;
$$;


-- Creating the trigger

CREATE TRIGGER trg_status_audit
AFTER UPDATE ON appointment
FOR EACH ROW
EXECUTE FUNCTION log_status_change();
```

### Expected Output

- The trigger executes automatically after an UPDATE on the appointment table.
- It checks whether the appointment status has changed.
- If the status changes, a record is inserted into `appointment_log`.
- The log stores appointment ID, old status, new status and timestamp.
- If the status does not change, no log entry is created.

### Verification Query

sql

```sql
SELECT *
FROM appointment_log;
```

---

# 4\. Transactions and Savepoints

**Difficulty:** Medium\
**Marks:** 5

### Aim

To understand transaction management using `BEGIN`, `SAVEPOINT`, `ROLLBACK TO SAVEPOINT` and `COMMIT` in PostgreSQL.

### SQL Code

sql

```sql
-- Step 1: Start a transaction

BEGIN;


-- Step 2: Insert a new appointment

INSERT INTO appointment (
    appointment_id,
    patient_id,
    doctor_id,
    appointment_date,
    appointment_time,
    status
)
VALUES (
    705,
    5,
    4,
    '2026-08-03',
    '14:00:00',
    'Scheduled'
);


-- Step 3: Create a savepoint

SAVEPOINT after_booking;


-- Step 4: Perform an incorrect update

UPDATE appointment
SET status = 'Completed'
WHERE appointment_id = 705;


-- Step 5: Roll back the incorrect update

ROLLBACK TO SAVEPOINT after_booking;


-- Step 6: Commit the transaction

COMMIT;
```

### Verification Query

sql

```sql
SELECT *
FROM appointment
WHERE appointment_id = 705;
```

### Expected Output

| Column | Expected Value |
| --- | --- |
| appointment\_id | 705 |
| patient\_id | 5 |
| doctor\_id | 4 |
| appointment\_date | 2026-08-03 |
| appointment\_time | 14:00:00 |
| status | Scheduled |

### Explanation

1. `BEGIN` starts a new transaction.
2. `INSERT` creates a new appointment.
3. `SAVEPOINT after_booking` creates a savepoint.
4. `UPDATE` mistakenly changes the status to Completed.
5. `ROLLBACK TO SAVEPOINT` undoes only the incorrect update.
6. `COMMIT` permanently saves the appointment with its original Scheduled status.

---

# CONCLUSION

In this DBMS lab assignment, four important PostgreSQL concepts were implemented successfully:

1. **Stored Procedures:** Created procedures for patient registration, treatment and prescription entry.
2. **Explicit Cursors:** Created a function to retrieve doctor appointment summaries using OPEN, FETCH, LOOP and CLOSE.
3. **Triggers:** Implemented an automatic audit log for appointment status changes.
4. **Transactions and Savepoints:** Used transaction control statements to undo incorrect updates while preserving valid database operations.

These practical exercises helped understand database programming, automation, auditing and transaction management using PostgreSQL and PL/pgSQL.

---

**END OF DBMS LAB ASSIGNMENT**
