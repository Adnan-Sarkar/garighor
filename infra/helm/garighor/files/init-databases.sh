#!/bin/bash
set -e

create_service_db() {
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
    -v db="$1" -v role="$2" -v pw="$3" <<'SQL'
CREATE ROLE :"role" LOGIN PASSWORD :'pw';
CREATE DATABASE :"db" OWNER :"role";
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
SQL
}

create_service_db users_db users_app "$USERS_DB_PASSWORD"
create_service_db spaces_db spaces_app "$SPACES_DB_PASSWORD"
create_service_db sessions_db sessions_app "$SESSIONS_DB_PASSWORD"
create_service_db billing_db billing_app "$BILLING_DB_PASSWORD"