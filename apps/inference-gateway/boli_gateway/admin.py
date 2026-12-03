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
FLASH = os.environ.get("ENDPOINT_FLASH", "http://worker-flash:9000")
TRANSCRIBE = os.environ.get("ENDPOINT_TRANSCRIBE", "http://worker-transcribe:9000")
GLOBAL = os.environ.get("ENDPOINT_GLOBAL", "http://worker-global:9000")
LITE = os.environ.get("ENDPOINT_LITE", "http://worker-lite:9000")
EXPRESSIVE = os.environ.get("ENDPOINT_EXPRESSIVE", "http://worker-expressive:9000")
CHATTERBOX_LANGS = "hi en ar da de el es fi fr he it ja ko ms nl no pl pt ru sv sw tr zh".split()
INDIC = os.environ.get("ENDPOINT_INDIC")  # IndicF5 weights are gated; unset until a worker exists

# Public ids never expose upstream engines (R4). (id, version, capability, engine, endpoint, gpu, langs, licence, mult)
MODELS = [
    ("boli-flash-1", "2026-12-01", "tts", "kokoro", FLASH, "cpu", ["hi", "en"], "Apache-2.0", 1.0),
    # Natural, emotional speech. TODO(open-question): multiplier once cost per character is measured on GPU.
    # Ten world languages (no Hindi). TODO(open-question): multiplier once cost per character is measured on GPU.
    (
        "boli-global-1",
        "2026-12-04",
        "tts",
        "qwen3",
        GLOBAL,
        "cpu",
        "zh en ja ko de fr ru pt es it".split(),
        "Apache-2.0",
        1.0,
    ),
    # Tiny English engine, near-instant on CPU.
    ("boli-lite-1", "2026-12-04", "tts", "kitten", LITE, "cpu", ["en"], "Apache-2.0", 1.0),
    ("boli-expressive-1", "2026-12-04", "tts", "chatterbox", EXPRESSIVE, "cpu", CHATTERBOX_LANGS, "MIT", 1.0),
    # TODO(open-question): ASR pricing is not in the PRD; 15 credits per audio second = the 900 chars/min equivalence.
    ("boli-transcribe-1", "2026-12-01", "asr", "faster-whisper", TRANSCRIBE, "cpu", ["hi", "en", "multi"], "MIT", 15.0),
]
if INDIC:
    MODELS.append(
        (
            "boli-indic-1",
            "2026-12-01",
            "tts",
            "indicf5",
            INDIC,
            "gpu-24gb",
            ["hi", "bn", "gu", "kn", "ml", "mr", "or", "pa", "ta", "te", "as"],
            "MIT",
            1.0,
        )
    )
PRESETS = [
    ("preset_meera", "Meera", ["hi", "en"]),
    ("preset_kavya", "Kavya", ["hi", "en"]),
    ("preset_arjun", "Arjun", ["hi", "en"]),
    ("preset_rohan", "Rohan", ["hi", "en"]),
    ("preset_aria", "Aria", ["en"]),
    ("preset_james", "James", ["en"]),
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
    for mid, ver, cap, engine, url, gpu, langs, lic, mult in MODELS:
        await conn.execute(
            """INSERT INTO models (id, version, capability, engine, endpoint_url, gpu_class, languages, weights_license,
                 license_audited_at, credit_multiplier) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
               ON CONFLICT (id) DO UPDATE SET version = EXCLUDED.version, endpoint_url = EXCLUDED.endpoint_url,
                 capability = EXCLUDED.capability, engine = EXCLUDED.engine, languages = EXCLUDED.languages,
                 gpu_class = EXCLUDED.gpu_class, weights_license = EXCLUDED.weights_license,
                 credit_multiplier = EXCLUDED.credit_multiplier, status = 'ga'""",
            *(mid, ver, cap, engine, url, gpu, langs, lic, date(2026, 12, 1), mult),
        )
    await conn.execute("UPDATE models SET status = 'retired' WHERE NOT (id = ANY($1::text[]))", [m[0] for m in MODELS])
    for vid, name, langs in PRESETS:
        await conn.execute(
            """INSERT INTO voices (id, name, kind, engine, languages, visibility, status)
               VALUES ($1,$2,'preset','kokoro',$3,'public','ready')
               ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, engine = EXCLUDED.engine,
                 languages = EXCLUDED.languages""",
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
