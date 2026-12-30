FROM postgres:17-alpine
COPY --chmod=0644 init.sh /docker-entrypoint-initdb.d/10-init.sh
COPY --chmod=0644 schema.sql /schema.sql
