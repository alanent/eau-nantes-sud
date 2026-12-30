"""La seule commande avant de publier le jumeau : range les gros fichiers changés, puis donne à chaque fichier son empreinte. Ensuite : git add, commit, et la mise en ligne.

    .venv/bin/python -I app/scripts/jumeau_avant_publication.py [--site=dossier du jumeau] [--numero=101] [--grain : après un retour en arrière, voir jumeau_versions.py] [--controle : ne change rien, s'arrête en erreur si la commande a été oubliée]

Sans changement, elle ne refait rien (quelques secondes). Si tout est à ranger (1 100 fichiers), elle travaille par lots de 200 pour laisser passer les autres gros travaux du Mac."""
import os, subprocess, sys
ICI = os.path.dirname(os.path.abspath(__file__)); GARDE = next((g for g in (os.path.join(ICI, d, "data/jumeau/atelier/garde.py") for d in ("../..", "../../../../..")) if os.path.exists(g)), None)
A = sys.argv[1:]; site = [a for a in A if a.startswith(("--site=", "--timbres="))]; seul = [sys.executable, "-I", GARDE, "seul"] if GARDE and not os.environ.get("LIBRE") else []      # LIBRE=1 : le verrou est déjà pris par celui qui lance


def lance(*c, derriere=False):
    r = subprocess.run([*(seul if derriere else []), sys.executable, "-I", f"{ICI}/{c[0]}", *c[1:]], stdout=subprocess.PIPE, text=True); print(r.stdout, end="", flush=True); return r


if "--controle" in A: sys.exit(lance("jumeau_ranger.py", *site, "--controle").returncode | lance("jumeau_versions.py", *site[:1], "--controle").returncode)
while lance("jumeau_ranger.py", *site, "--controle").returncode:
    r = lance("jumeau_ranger.py", *site, "--lot=200", derriere=True)
    if r.returncode: sys.exit(r.returncode)
sys.exit(lance("jumeau_versions.py", *[a for a in A if not a.startswith("--timbres=")]).returncode)
