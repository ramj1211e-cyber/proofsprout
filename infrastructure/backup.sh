#!/bin/sh
set -eu
umask 077
while true; do
  file="/backup/proofsprout-$(date -u +%Y%m%dT%H%M%SZ).dump"
  pg_dump -h db -U sprout -d proofsprout -Fc --no-owner --no-acl > "$file.tmp"
  pg_restore -l "$file.tmp" >/dev/null
  mv "$file.tmp" "$file"
  date -u +%FT%TZ > /status/latest
  chmod 644 /status/latest
  find /backup -name 'proofsprout-*.dump' -type f -mtime +13 -delete
  sleep 86400
done
