#!/usr/bin/env bash
# Reset dữ liệu demo về trạng thái ban đầu (xóa mọi thanh toán, hàng chờ duyệt, log do lần demo trước tạo ra).
# Dùng: DATABASE_URL=postgresql://user:pass@host:5432/db ./reset.sh
set -euo pipefail
cd "$(dirname "$0")"
: "${DATABASE_URL:?Cần đặt DATABASE_URL}"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f 01_schema_additions.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f 02_seed.sql
psql "$DATABASE_URL" -c "SELECT (SELECT count(*) FROM emails) AS emails, (SELECT count(*) FROM invoices) AS invoices, (SELECT balance FROM wallet) AS balance;"
