#!/usr/bin/env python3
"""Abre uma task no QA Flow: cria o fichário QA-<id> com 4 notas (TASK, PLANO-IA, ROTEIRO-MANUAL, RELATORIO),
com a 01-TASK já preenchida, e conecta o fichário ao agente de QA. Rodar no terminal do Orchestrator.

Uso: qa-new-task.py <id-clickup> --title "Título" --text-file task.md [--conf ~/.qa-flow/<proj>/qa.conf] [--agent "Vigia 2 · QA"] [--dry-run]
Os modelos ficam em ~/.claude/software-factory-template/qa/notes/ (ou ao lado deste script, em ../notes).
"""
import argparse, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "notes")
if not os.path.isdir(TPL):
    TPL = os.path.expanduser("~/.claude/software-factory-template/qa/notes")
NOTES = [("01-TASK", "slate"), ("02-PLANO-IA", "green"), ("03-ROTEIRO-MANUAL", "orange"), ("04-RELATORIO", "#C0392B")]


def conf(path):
    out = {}
    if path and os.path.exists(path):
        for ln in open(path, encoding="utf-8"):
            m = re.match(r'^([A-Z_]+)="(.*?)"', ln.strip())
            if m:
                out[m.group(1)] = m.group(2)
    return out


def run(cmd, dry):
    print("+", " ".join(c.splitlines()[0][:60] for c in cmd[:4]), "..." if len(cmd) > 4 else "")
    if dry:
        return True
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("  ERRO:", (r.stderr or r.stdout).strip())
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id")
    ap.add_argument("--title", required=True)
    ap.add_argument("--text-file", required=True)
    ap.add_argument("--conf", default="")
    ap.add_argument("--agent", default="", help="agente de QA (sobrepõe QA_AGENT do conf), ex.: segundo agente")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", a.id):
        sys.exit("ID inválido.")
    agent = a.agent or conf(a.conf).get("QA_AGENT", "Vigia · QA")
    stack = f"QA-{a.id}"
    body = open(a.text_file, encoding="utf-8").read().strip()
    fail = 0
    for name, color in NOTES:
        tpl = open(os.path.join(TPL, name + ".md"), encoding="utf-8").read().replace("QA-XXX", stack)
        if name == "01-TASK":
            tpl = f"# {stack} — 01-TASK · {a.title}\n\n{body}\n"
        fail += 0 if run(["maestri", "note", "create", tpl, "--name", f"{stack}-{name}", "--stack", stack, "--color", color], a.dry_run) else 1
    fail += 0 if run(["maestri", "connect", stack, agent], a.dry_run) else 1
    print(f"\nFichário {stack} {'(simulado) ' if a.dry_run else ''}pronto, ligado a '{agent}'. Falhas: {fail}.")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
