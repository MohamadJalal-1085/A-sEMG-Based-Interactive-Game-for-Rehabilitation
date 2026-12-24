# Database schema

This folder holds `schema.sql`, a reference copy of the PostgreSQL schema (tables, keys, indexes) of the web part. It contains the structure only, with no data and no passwords.

Project tables: `patient`, `physiotherapist`, `assignment`, `session`.
Django tables: authentication, permissions, admin log, sessions and the JWT token blacklist.

## How the database is created

The official way is Django migrations:

    cd web/backend-service
    python manage.py migrate

`schema.sql` is for reading and for checking the design. Do not load it and then run `migrate` on the same database, because Django would try to create the tables again.

## How `schema.sql` was made

    pg_dump -U emg_app -h localhost -s --no-owner --no-privileges -f web/database/schema/schema.sql emg_rehab

It was tested by loading it into an empty database: 16 tables were created with no errors.