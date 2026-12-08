-- Keep your data, just make phone numbers unique (run only if you do NOT want to rebuild).
USE hospital_db;

-- Step 1: look for phone numbers that are already used more than once
SELECT phone, COUNT(*) AS times_used, GROUP_CONCAT(name) AS patients
FROM patients GROUP BY phone HAVING COUNT(*) > 1;

-- Step 2: only if Step 1 returned NO rows, add the rule:
ALTER TABLE patients ADD UNIQUE (phone);
-- If Step 1 returned rows, delete or fix those duplicate patients first
-- (a patient with appointments must have the appointments cancelled before deleting).
