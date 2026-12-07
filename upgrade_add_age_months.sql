-- Run once on an EXISTING database (adds the months column for infants)
ALTER TABLE patients ADD COLUMN age_months INT NULL AFTER age;
