# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Verify private plan/history RLS with disposable rows inside a rolled-back transaction.

Run: PYTHONPATH=backend .venv/bin/python scripts/check_supabase_isolation.py
Never prints credentials, user records, or connection strings. No emails are sent.
"""
import uuid

import psycopg

from app.settings import Settings


def check():
    users = [uuid.uuid4(), uuid.uuid4()]
    parents = [uuid.uuid4(), uuid.uuid4()]
    conversations = [uuid.uuid4(), uuid.uuid4()]
    saved = [uuid.uuid4(), uuid.uuid4()]
    tasks = [uuid.uuid4(), uuid.uuid4()]
    with psycopg.connect(Settings().supabase_db_url, connect_timeout=10) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("select id from public.catalog_records where published limit 1")
                catalog_id = cur.fetchone()[0]
                for i, user in enumerate(users):
                    cur.execute("insert into auth.users(id,email) values (%s,%s)", (user, f"compass-qa-{user}@emory.edu"))
                    cur.execute("insert into public.conversations(id,user_id,title,snapshot) values(%s,%s,'QA rollback','{}')", (conversations[i], user))
                    cur.execute("insert into public.external_opportunities(id,user_id,title,external_url) values(%s,%s,'QA rollback','https://example.edu/qa')", (parents[i], user))
                    cur.execute("insert into public.saved_items(id,user_id,catalog_record_id) values(%s,%s,%s)", (saved[i], user, catalog_id))
                    cur.execute("insert into public.tasks(id,user_id,external_opportunity_id,title) values(%s,%s,%s,'QA rollback')", (tasks[i], user, parents[i]))
                cur.execute("set local role authenticated")
                cur.execute("select set_config('request.jwt.claim.sub',%s,true)", (str(users[0]),))
                for table, ids in [('conversations', conversations), ('external_opportunities', parents), ('saved_items', saved), ('tasks', tasks)]:
                    cur.execute(psycopg.sql.SQL("select id from public.{} where id = any(%s)").format(psycopg.sql.Identifier(table)), (ids,))
                    assert [row[0] for row in cur.fetchall()] == [ids[0]], f"{table}: cross-user read"
                    cur.execute(psycopg.sql.SQL("update public.{} set updated_at=now() where id=%s").format(psycopg.sql.Identifier(table)), (ids[1],))
                    assert cur.rowcount == 0, f"{table}: cross-user update"
                cur.execute("update public.conversations set archived=true where id=%s", (conversations[0],))
                assert cur.rowcount == 1
                cur.execute("update public.tasks set completed=true where id=%s", (tasks[0],))
                assert cur.rowcount == 1
                cur.execute("savepoint wrong_owner")
                try:
                    cur.execute("insert into public.tasks(user_id,external_opportunity_id,title) values(%s,%s,'forbidden')", (users[0], parents[1]))
                except psycopg.Error:
                    cur.execute("rollback to savepoint wrong_owner")
                else:
                    raise AssertionError("Cross-user task attachment was accepted")
                cur.execute("savepoint forged_user")
                try:
                    cur.execute("insert into public.conversations(id,user_id,title,snapshot) values(%s,%s,'forbidden','{}')", (uuid.uuid4(), users[1]))
                except psycopg.errors.InsufficientPrivilege:
                    cur.execute("rollback to savepoint forged_user")
                else:
                    raise AssertionError("Cross-user conversation insert was accepted")
        finally:
            conn.rollback()
    print("PASS: conversation/plan/task isolation, own updates and ownership checks. All QA rows rolled back.")


if __name__ == '__main__':
    try:
        check()
    except Exception as exc:
        print(f"FAIL: {type(exc).__name__}; no credentials or account data logged.")
        raise SystemExit(1) from None
