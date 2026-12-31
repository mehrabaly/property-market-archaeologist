"""Windows-only operator console. No GitHub secrets or browser cookies are copied."""

import getpass, os, subprocess, sys, webbrowser
from pathlib import Path
import psycopg
from tracker import main

PROJECT = "abfteuohergtyxqfvjkz"
SERVICE = "LahoreMarket-" + PROJECT
ROLE = "market_desktop"
SQL = """begin;
create role market_desktop login noinherit;
grant usage on schema market to market_desktop;
grant select,insert on market.runs,market.observations,market.versions,market.averages to market_desktop;
grant update on market.runs to market_desktop;
grant select on market.snapshots,market.benchmarks to market_desktop;
grant usage on all sequences in schema market to market_desktop;
do $$ declare n text; pw text := replace(gen_random_uuid()::text||gen_random_uuid()::text,'-',''); begin
foreach n in array array['runs','observations','versions','averages','benchmarks'] loop
execute format('create policy desktop_access on market.%I for all to market_desktop using(true) with check(true)',n);
end loop;
execute format('alter role market_desktop password %L',pw);
perform set_config('market.setup',pw,true);
end $$;
select current_setting('market.setup') as desktop_key;
commit;"""


def connection(key):
    from urllib.parse import quote

    return f"postgresql://{ROLE}.{PROJECT}:{quote(key,safe='')}@aws-1-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require&connect_timeout=20"


def setup():
    import keyring

    key = keyring.get_password(SERVICE, ROLE)
    if not key:
        if "scheduled" in sys.argv:
            raise SystemExit(
                "Start StartMarket.cmd manually to configure your account first."
            )
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", "$input | Set-Clipboard"],
            input=SQL,
            text=True,
            check=True,
        )
        print(
            "First setup: the SQL for a dedicated desktop login is on your clipboard."
        )
        print(
            "Paste it into the new Supabase SQL Editor tab, review it, and click Run once."
        )
        print("Copy only the desktop_key result. Paste it below. Input is hidden.")
        webbrowser.open(f"https://supabase.com/dashboard/project/{PROJECT}/sql/new")
        key = getpass.getpass("Desktop key: ").strip()
        if len(key) != 64 or not all(c in "0123456789abcdef" for c in key):
            raise SystemExit("Expected the 64-character desktop_key result.")
        with psycopg.connect(connection(key)) as db:
            db.execute("select id from market.runs limit 1")
        keyring.set_password(SERVICE, ROLE, key)
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "Set-Clipboard -Value ([string]::Empty)",
            ]
        )
        print("Saved in Windows Credential Manager.")
    os.environ["DATABASE_URL"] = connection(key)


def schedule():
    # The cloud job runs first. Desktop takes over only when it does not finish.
    action = f'cmd.exe /d /c ""{Path("StartMarket.cmd").resolve()}" scheduled"'
    subprocess.run(
        [
            "schtasks.exe",
            "/Create",
            "/TN",
            SERVICE,
            "/SC",
            "HOURLY",
            "/MO",
            "12",
            "/ST",
            "06:27",
            "/IT",
            "/TR",
            action,
        ],
        check=True,
    )


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    setup()
    if "scheduled" not in sys.argv:
        if subprocess.run(
            ["schtasks.exe", "/Query", "/TN", SERVICE], capture_output=True
        ).returncode:
            if input(
                "Enable desktop fallback at 06:27 and 18:27 local time while logged in? [Y/n] "
            ).lower() in ("", "y", "yes"):
                schedule()
    main(interactive=True)
    if "scheduled" not in sys.argv:
        webbrowser.open(Path("site/index.html").resolve().as_uri())
