#!/usr/bin/env python3
"""Abre uma tarefa na fábrica: cria o fichário TASK-NNN com as 9 notas, preenche o 00-TASK,
conecta os agentes e (opcional) registra no FACTORY-BOARD. Rodar no terminal do Orchestrator.

Uso:
  new-task.py TASK-001 --clickup 86abc123 --title "Título curto" --slug slug-em-ingles \
      --text-file texto-literal.md [--track express|medio|full] [--ui] [--type feat] [--agents "..."] [--dry-run]
  new-task.py TASK-001 --track medio --promote-from express [--ui]     (promove: cria só o que falta)

Trilhas (só cria as notas e conecta os agentes que a trilha usa: menos tokens, menos ruído):
  express  00, 05, 07, 08                     agentes: Forja Vigia Farol
  medio    00, 01*, [03 se --ui], 05, 06, 07, 08   agentes: Lumen [Prisma] Forja Vigia Farol
           (*01-PRD leva a seção "Notas técnicas": o mini-TECHSPEC; Girder não entra)
  full     00 a 08                            agentes: todos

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
TRACKS = {
    "express": {"notes": ["00-TASK", "05-IMPLEMENTATION", "07-RELEASE", "08-MANUAL-TEST"], "agents": ["Forja", "Vigia", "Farol"]},
    "medio": {"notes": ["00-TASK", "01-PRD", "05-IMPLEMENTATION", "06-QA-REPORT", "07-RELEASE", "08-MANUAL-TEST"],
              "agents": ["Lumen", "Forja", "Vigia", "Farol"]},
    "full": {"notes": [n for n, _ in NOTES], "agents": DEFAULT_AGENTS.split()},
}
STAGE_NOTE = {"prd": "01-PRD", "techspec": "02-TECHSPEC", "design": "03-DESIGN", "qa": "06-QA-REPORT", "release": "07-RELEASE"}


def plan(track, ui):
    """Notas e agentes de uma trilha. --ui acrescenta 03-DESIGN e Prisma (na trilha médio)."""
    notes, agents = list(TRACKS[track]["notes"]), list(TRACKS[track]["agents"])
    if ui and track == "medio":
        notes.insert(notes.index("05-IMPLEMENTATION"), "03-DESIGN")
        agents.insert(agents.index("Forja"), "Prisma")
    order = [n for n, _ in NOTES]
    return sorted(notes, key=order.index), agents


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
    print("+", " ".join((c if len(c) < 60 else c.splitlines()[0][:50] + "…") for c in cmd[:6]))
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
    ap.add_argument("--track", choices=list(TRACKS), default="full")
    ap.add_argument("--ui", action="store_true", help="a tarefa tem interface (inclui 03-DESIGN e Prisma na trilha médio)")
    ap.add_argument("--promote-from", choices=["express", "medio"], help="promove uma tarefa existente: cria só as notas/agentes que faltam")
    ap.add_argument("--agents", default=os.environ.get("FACTORY_AGENTS", ""), help="sobrescreve a lista de agentes da trilha")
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

    notes, agents = plan(a.track, a.ui)
    if a.agents:
        agents = a.agents.split()
    if a.promote_from:
        old_notes, old_agents = plan(a.promote_from, a.ui)
        notes = [n for n in notes if n not in old_notes]
        agents = [g for g in agents if g not in old_agents]
    colors = dict(NOTES)
    failures = 0
    for name in notes:
        color = colors[name]
        tpl = open(os.path.join(FACTORY, "templates", name + ".md"), encoding="utf-8").read().replace("TASK-XXX", a.task)
        if name == "00-TASK":
            tpl = tpl.replace(f"# {a.task} — <título curto>", f"# {a.task} — {a.title}")
            tpl = tpl.replace('title: ""', f'title: "{a.title}"')
            tpl = re.sub(r'source: ""[^\n]*', f'source: "{source}"', tpl)
            tpl = re.sub(r"repos: \[\][^\n]*", "repos: [" + ", ".join(repos) + "]", tpl)
            tpl = re.sub(r"base_branch: \S+", f"base_branch: {base}", tpl)
            tpl = tpl.replace("<texto literal do pedido>", f"{original}\n\nConvenção de branch: {branch} (base {base}; PR para {base}).")
            tpl = tpl.replace("status: CREATED", f"track: {a.track}\nstatus: CREATED")
            for stage, note in STAGE_NOTE.items():
                if note not in notes and not (stage == "qa" and "08-MANUAL-TEST" in notes):
                    tpl = tpl.replace(f"  {stage}: pending", f"  {stage}: skipped", 1)
                    if stage == "prd":
                        tpl = tpl.replace("  prd: required", "  prd: n/a", 1)
                    if stage == "qa":
                        tpl = tpl.replace("  qa: required", "  qa: n/a", 1)
        ok = run(["maestri", "note", "create", tpl, "--name", f"{a.task}-{name}", "--stack", a.task, "--color", color], a.dry_run)
        failures += 0 if ok else 1
    for ag in agents:
        failures += 0 if run(["maestri", "connect", a.task, ag], a.dry_run) else 1

    print(f"\nFichário {a.task} [{a.track}] {"(simulado) " if a.dry_run else ""}{"promovido" if a.promote_from else "criado"}: "
          f"{len(notes)} nota(s), {len(agents)} agente(s) conectado(s). Branch sugerida: {branch}. Falhas: {failures}.")
    print("Próximo: registrar o tamanho em 'Decisões' do 00-TASK, board.py task-set/queue, metrics.py log e despachar o primeiro agente.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
