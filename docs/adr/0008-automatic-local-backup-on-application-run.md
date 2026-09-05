# Automatic local backup while the application runs

**Status:** accepted

The MVP will create local automatic backups without installing a background
service. Automatic backup is enabled by default. When taskMy starts and while
it remains open, the application checks the last successful automatic backup.
If at least seven days have passed, it creates a versioned backup package in
the configured directory.

The default directory is the `backups` folder inside the taskMy application
data directory. The user can disable automatic backup or choose another local
directory. The application keeps the eight most recent automatic backups.
Manual backups are not removed by this retention policy.

## Consequences

- Automatic backup remains a local operation and does not synchronize devices.
- A closed application does not create backups until its next launch.
- Automatic and manual backups use the same versioned and validated package.
- A failed backup does not update the last-success timestamp or remove an
  earlier valid backup.
- Restoration continues to require validation, preservation of the current
  database, and explicit confirmation.
- A backup on the same disk helps with corruption and accidental changes, but
  an external directory is needed to protect against device or disk loss.
