#!/bin/sh
set -eu

if [ "${#CAREERSIGNAL_APP_DB_PASSWORD}" -lt 16 ]; then
    printf '%s\n' 'Set CAREERSIGNAL_APP_DB_PASSWORD to at least 16 characters.' >&2
    exit 1
fi

# Use psql's client-side password handling. Run the container without a TTY.
printf '%s\n%s\n' "$CAREERSIGNAL_APP_DB_PASSWORD" "$CAREERSIGNAL_APP_DB_PASSWORD" |
    psql -X -v ON_ERROR_STOP=1 \
        -c "SET password_encryption = 'scram-sha-256'" \
        -c '\password careersignal_app' \
        -c 'ALTER ROLE careersignal_app LOGIN'
