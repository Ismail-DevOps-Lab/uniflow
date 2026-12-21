"""Installation de la source UniFlow depuis son ZIP, dans le dossier courant."""
import argparse
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from datetime import datetime
from zipfile import ZipFile

parser = argparse.ArgumentParser()
parser.add_argument("--copier", action="store_true")
parser.add_argument("--postgres", action="store_true")
args = parser.parse_args()
root = Path.cwd().resolve()
if root.name.lower() != "uniflow":
    sys.exit("Place-toi dans ton dossier uniflow puis relance la commande.")
if sys.version_info < (3, 11):
    sys.exit("Utilise Python 3.11 ou plus récent.")
backup = root.parent / ("uniflow-sauvegarde-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
with ZipFile(sys.argv[0]) as archive:
    changes = {}
    for name in archive.namelist():
        if not name.startswith("uniflow/") or name.endswith("/"):
            continue
        target = root / name[8:]
        if target.resolve() != target or not target.is_relative_to(root) or ".." in target.parts:
            sys.exit(f"Chemin inattendu : {target}")
        if target.exists() and not target.is_file():
            sys.exit(f"Un dossier occupe le chemin {target}")
        content = archive.read(name)
        if target.exists():
            before = target.read_bytes()
            if name == "uniflow/.gitignore":
                rules = before.decode("utf-8-sig").splitlines()
                missing = [line for line in content.decode().splitlines()
                           if line and not line.startswith("#") and line not in rules]
                if not missing:
                    continue
                content = before + ("\n# UniFlow\n" + "\n".join(missing)+"\n").encode()
            if before == content:
                continue
            save = backup / target.relative_to(root)
            save.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, save)
        changes[target] = content
    if backup.exists():
        print("Sauvegarde :", backup)
    for path, content in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
print("Fichiers mis à jour :", len(changes))
if args.copier:
    sys.exit(0)

def run(*cmd):
    subprocess.run(list(map(str,cmd)),check=True)

python = root / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
if not python.exists():
    run(sys.executable,"-m","venv",".venv")
run(python,"-m","pip","install","-r","requirements-dev.txt")
if args.postgres:
    if not shutil.which("docker"):
        sys.exit("Sources installées. Installe et démarre Docker Desktop, puis relance avec --postgres.")
    env = root / ".env"
    if not env.exists():
        password = secrets.token_hex(20)
        with env.open("x",encoding="utf-8") as f:
            f.write(f"POSTGRES_PASSWORD={password}\nDATABASE_URL=postgresql+psycopg://uniflow:{password}@127.0.0.1:55432/uniflow\n")
    run(python,"-c","from dotenv import dotenv_values; import os; c=dotenv_values('.env'); u=c.get('DATABASE_URL',''); assert c.get('POSTGRES_PASSWORD') and u.startswith('postgresql+psycopg://uniflow:') and u.endswith('@127.0.0.1:55432/uniflow') and all(os.getenv(k,v)==v for k,v in c.items() if k in ['DATABASE_URL','POSTGRES_PASSWORD']), 'Verifier .env et .env.example. Parametres incompatibles.'")
    run("docker","compose","up","-d","--wait","db")
print("UniFlow : http://127.0.0.1:8000")
try:
    run(python,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000")
except KeyboardInterrupt:
    pass
