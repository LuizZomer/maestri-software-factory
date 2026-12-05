#!/usr/bin/env python3
"""Abre uma tarefa na fábrica: cria o fichário TASK-NNN com as 9 notas, preenche o 00-TASK,
conecta os agentes e (opcional) registra no FACTORY-BOARD. Rodar no terminal do Orchestrator.

Uso:
  new-task.py TASK-001 --clickup 86abc123 --title "Título curto" --slug slug-em-ingles \
      --text-file texto-literal.md [--type feat] [--agents "Lumen Girder ..."] [--dry-run]

Lê software-factory/factory.conf (REPOS, BASE_BRANCH) e os templates em software-factory/templates/.
Cores válidas do Maestri: yellow, pink, blue, green, orange, purple, white, charcoal, slate, midnight ou #hex.
"""
import argparse, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACTORY = os.path.dirname(HERE)
NOTES = [("00-TASK", "slate"), ("01-PRD", "blue"), ("02-TECHSPEC", "purple"), ("03-DESIGN", "pink"),
         ("04-TEST-PLAN", "green"), ("05-IMPLEMENTATION", "orange"), ("06-QA-REPORT", "#C0392B"), ("07-RELEASE", "yellow"),
         ("08-MANUAL-TEST", "#16A085")]
DEFAULT_AGENTS = "Lumen Girder Prisma Forja Vigia Farol"


def conf():
    out = {}
    path = os.path.join(FACTORY, "factory.conf")
    if os.path.exists(path):
        for ln in open(path, encoding="utf-8"):
            m = re.match(r'^([A-Z_]+)="(.*?)"', ln.strip())
            if m:
                out[m.group(1)] = m.group(2)
    return out


def run(cmd, dry):
    print("+", " ".join(cmd[:4]), "..." if len(cmd) > 4 else "")
    if dry:
        return True
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("  ERRO:", (r.stderr or r.stdout).strip())
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task")
    ap.add_argument("--clickup", default="")
    ap.add_argument("--title", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--type", default="feat")
    ap.add_argument("--text-file")
    ap.add_argument("--agents", default=os.environ.get("FACTORY_AGENTS", DEFAULT_AGENTS))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"TASK-\d{3,}", a.task):
        sys.exit("TASK inválido (esperado TASK-NNN).")

    c = conf()
    repos = [os.path.basename(r.rstrip("/")) for r in c.get("REPOS", "").split()]
    base = c.get("BASE_BRANCH", "develop")
    branch = f"{a.type}/CU-{a.clickup}-{a.slug}" if a.clickup else f"{a.type}/{a.slug}"
    original = open(a.text_file, encoding="utf-8").read().strip() if a.text_file else "<texto literal do pedido>"
    source = f"https://app.clickup.com/t/{a.clickup}" if a.clickup else "pedido direto"

    failures = 0
    for name, color in NOTES:
        tpl = open(os.path.join(FACTORY, "templates", name + ".md"), encoding="utf-8").read().replace("TASK-XXX", a.task)
        if name == "00-TASK":
            tpl = tpl.replace(f"# {a.task} — <título curto>", f"# {a.task} — {a.title}")
            tpl = tpl.replace('title: ""', f'title: "{a.title}"')
            tpl = re.sub(r'source: ""[^\n]*', f'source: "{source}"', tpl)
            tpl = re.sub(r"repos: \[\][^\n]*", "repos: [" + ", ".join(repos) + "]", tpl)
            tpl = re.sub(r"base_branch: \S+", f"base_branch: {base}", tpl)
            tpl = tpl.replace("<texto literal do pedido>", f"{original}\n\nConvenção de branch: {branch} (base {base}; PR para {base}).")
        ok = run(["maestri", "note", "create", tpl, "--name", f"{a.task}-{name}", "--stack", a.task, "--color", color], a.dry_run)
        failures += 0 if ok else 1
    for ag in a.agents.split():
        failures += 0 if run(["maestri", "connect", a.task, ag], a.dry_run) else 1

    print(f"\nFichário {a.task} {"(simulado) " if a.dry_run else ""}criado. Branch sugerida: {branch}. Falhas: {failures}.")
    print("Próximo: escolher a trilha em 'Decisões' do 00-TASK, board.py task-set/queue e despachar o primeiro agente.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
