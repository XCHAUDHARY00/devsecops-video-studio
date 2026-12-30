#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Negative control as the local schema owner versus actual restricted API role.
# Does not disable RLS in the running application or expose real data.
docker compose exec -T db psql -U postgres -d studio -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;
SELECT 'negative_control_owner_can_see_bob' AS test, count(*) AS visible
FROM wallets WHERE user_id=(SELECT id FROM accounts WHERE username='bob');
SELECT set_config('app.user_id',(SELECT id::text FROM accounts WHERE username='alice'),true);
SELECT set_config('app.other_id',(SELECT id::text FROM accounts WHERE username='bob'),true);
SET LOCAL ROLE studio_api;
SELECT 'restricted_role_cannot_see_bob' AS test,count(*) AS visible
FROM wallets WHERE user_id=current_setting('app.other_id')::uuid;
SELECT 'restricted_role_can_see_own_wallet' AS test,count(*) AS visible FROM wallets;
SELECT 'api_cannot_update_credit_balance' AS test, has_column_privilege('studio_api','wallets','credits','UPDATE') AS allowed;
SELECT 'api_can_reserve_credit' AS test, has_column_privilege('studio_api','wallets','reserved','UPDATE') AS allowed;
SELECT 'api_cannot_read_account_password_hash' AS test, has_column_privilege('studio_api','accounts','password_hash','SELECT') AS allowed;
ROLLBACK;
SQL
