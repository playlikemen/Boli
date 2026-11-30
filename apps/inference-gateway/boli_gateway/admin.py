"""Operator CLI. Uses DATABASE_ADMIN_URL (BYPASSRLS); every action writes audit_log (R24).

python -m boli_gateway.admin seed
python -m boli_gateway.admin create-org --name "Acme" --plan starter --grant 500000
python -m boli_gateway.admin create-key --org org_... --name default
python -m boli_gateway.admin revoke-key --key key_...
"""

import argparse
import asyncio
import json
import os
import secrets
from datetime import date

import asyncpg

from .auth import hash_key
from .ids import new_id

ALL_SCOPES = ["speech:write", "transcribe:write", "voices:read", "voices:write", "usage:read"]
MOCK = os.environ.get("RUNPOD_ENDPOINT_MOCK", "http://mock-worker:9000")

# Public ids never expose upstream engines (R4). Until M0 lands, both route to the mock worker.
MODELS = [
    (
        "boli-flash-1",
        "mock@2026-11-30",
        "tts",
        "mock",
        os.environ.get("RUNPOD_ENDPOINT_FLASH", MOCK),
        "cpu",
        ["hi", "en"],
        "Apache-2.0",
    ),
    (
        "boli-indic-1",
        "mock@2026-11-30",
        "tts",
        "mock",
        os.environ.get("RUNPOD_ENDPOINT_INDIC", MOCK),
        "cpu",
        ["hi", "bn", "gu", "kn", "ml", "mr", "or", "pa", "ta", "te", "as"],
        "MIT",
    ),
]
PRESETS = [
    ("preset_meera", "Meera - warm narration", ["hi", "en"]),
    ("preset_arjun", "Arjun - clear lecture", ["hi", "en"]),
    ("preset_kavya", "Kavya - bright explainer", ["hi"]),
]


async def audit(conn: asyncpg.Connection, action: str, target: str, org_id: str | None = None, **meta: object) -> None:
    await conn.execute(
        "INSERT INTO audit_log (org_id, actor_type, actor_id, action, target, metadata)"
        " VALUES ($1,'admin','cli',$2,$3,$4)",
        org_id,
        action,
        target,
        json.dumps(meta),
    )


async def create_org(conn: asyncpg.Connection, name: str, slug: str, plan: str, grant: int) -> str:
    org_id = new_id("org")
    await conn.execute(
        "INSERT INTO organizations (id, name, slug, plan) VALUES ($1,$2,$3,$4)", org_id, name, slug, plan
    )
    if grant:
        await conn.execute(
            "INSERT INTO credit_entries (org_id, kind, amount, note) VALUES ($1,'grant',$2,'initial grant')",
            org_id,
            grant,
        )
    await audit(conn, "org.created", org_id, org_id, plan=plan, grant=grant)
    return org_id


async def insert_key(conn: asyncpg.Connection, org_id: str, name: str, secret: str | None = None) -> str:
    secret = secret or "boli_live_" + secrets.token_urlsafe(32)
    key_id = new_id("key")
    await conn.execute(
        "INSERT INTO api_keys (id, org_id, name, key_hash, key_prefix, scopes) VALUES ($1,$2,$3,$4,$5,$6)",
        key_id,
        org_id,
        name,
        hash_key(secret),
        secret[:14],
        ALL_SCOPES,
    )
    await audit(conn, "key.created", key_id, org_id)
    return secret


async def seed(conn: asyncpg.Connection) -> None:
    for mid, ver, cap, engine, url, gpu, langs, lic in MODELS:
        await conn.execute(
            """INSERT INTO models (id, version, capability, engine, endpoint_url, gpu_class, languages, weights_license,
                 license_audited_at) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
               ON CONFLICT (id) DO UPDATE SET version = EXCLUDED.version, endpoint_url = EXCLUDED.endpoint_url""",
            mid,
            ver,
            cap,
            engine,
            url,
            gpu,
            langs,
            lic,
            date(2026, 11, 30),
        )
    for vid, name, langs in PRESETS:
        await conn.execute(
            """INSERT INTO voices (id, name, kind, engine, languages, visibility, status)
               VALUES ($1,$2,'preset','mock',$3,'public','ready') ON CONFLICT (id) DO NOTHING""",
            vid,
            name,
            langs,
        )
    demo_key = os.environ.get("DEMO_API_KEY")
    exists = await conn.fetchval("SELECT id FROM organizations WHERE slug = 'boli-demo'")
    if demo_key and not exists:
        org_id = await create_org(conn, "Boli public demo", "boli-demo", "starter", 500_000)
        await insert_key(conn, org_id, "studio-demo", demo_key)
        print(f"demo org {org_id} created")
    print("seed complete")


async def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    o = sub.add_parser("create-org")
    o.add_argument("--name", required=True)
    o.add_argument("--slug")
    o.add_argument("--plan", default="free")
    o.add_argument("--grant", type=int, default=20_000)
    k = sub.add_parser("create-key")
    k.add_argument("--org", required=True)
    k.add_argument("--name", default="default")
    r = sub.add_parser("revoke-key")
    r.add_argument("--key", required=True)
    args = ap.parse_args()
    conn = await asyncpg.connect(os.environ["DATABASE_ADMIN_URL"])
    try:
        async with conn.transaction():
            if args.cmd == "seed":
                await seed(conn)
            elif args.cmd == "create-org":
                slug = args.slug or args.name.lower().replace(" ", "-")
                print(await create_org(conn, args.name, slug, args.plan, args.grant))
            elif args.cmd == "create-key":
                print("Store this now; it is shown once:", await insert_key(conn, args.org, args.name))
            elif args.cmd == "revoke-key":
                await conn.execute("UPDATE api_keys SET revoked_at = now() WHERE id = $1", args.key)
                await audit(conn, "key.revoked", args.key)
                print("revoked (effective within 60s)")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
