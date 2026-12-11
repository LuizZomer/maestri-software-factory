#!/usr/bin/env python3
"""Edita o FACTORY-BOARD por seção/tabela (sem substituição de texto frágil).

Uso (rodar no terminal do Orchestrator/Maestro):
  board.py show
  board.py status                                   (resumo curto: andamento, aguardando, filas, lock; use no lugar do show)
  board.py next-id [--bump]
  board.py task-set TASK-001 [--title T] [--status S] [--stage E] [--owner A] [--block B]
  board.py queue Lumen [--busy "TASK-001 (PRD)"] [--queue "TASK-002"]    (use "—" para limpar)
  board.py lock TASK-001 --branch feat/x     |   board.py lock free
  board.py waiting add TASK-001 "Aprovar PRD"  |  board.py waiting rm TASK-001
  board.py done TASK-001 --prs "api#12, site#7"        (move de Em andamento p/ Concluídas)
Opções globais: --file caminho.md (teste sem Maestri) e --dry-run (imprime, não grava).
"""
import argparse, datetime, re, subprocess, sys

NOTE = "FACTORY-BOARD"
DASH = "—"


def load(path):
    if path:
        return open(path, encoding="utf-8").read()
    out = subprocess.run(["maestri", "note", "read", NOTE], capture_output=True, text=True, check=True).stdout
    lines = []
    for ln in out.splitlines():
        m = re.match(r"^\s*\d+\t(.*)$", ln)
        if m:
            lines.append(m.group(1))
    if not lines:
        sys.exit("Não consegui ler a nota FACTORY-BOARD (maestri note read).")
    return "\n".join(lines) + "\n"


def save(path, text, dry):
    if dry:
        print(text)
    elif path:
        open(path, "w", encoding="utf-8").write(text)
    else:
        subprocess.run(["maestri", "note", "write", NOTE, text], check=True, capture_output=True)


class Board:
    def __init__(self, text):
        self.lines = text.rstrip("\n").split("\n")

    def text(self):
        return "\n".join(self.lines) + "\n"

    def section(self, title):
        start = next((i for i, l in enumerate(self.lines) if l.strip().startswith("## " + title)), None)
        if start is None:
            sys.exit(f"Seção '{title}' não encontrada no board.")
        end = next((i for i in range(start + 1, len(self.lines)) if self.lines[i].startswith("## ")), len(self.lines))
        return start, end

    def table(self, title):
        """Retorna (indice_cabecalho, indice_fim_exclusivo) da tabela da seção."""
        s, e = self.section(title)
        rows = [i for i in range(s + 1, e) if self.lines[i].lstrip().startswith("|")]
        if len(rows) < 2:
            sys.exit(f"Tabela da seção '{title}' inválida.")
        return rows[0], rows[-1] + 1

    @staticmethod
    def cells(line):
        return [c.strip() for c in line.strip().strip("|").split("|")]

    @staticmethod
    def fmt(cells):
        return "| " + " | ".join(cells) + " |"

    def rows(self, title):
        h, e = self.table(title)
        return [(i, self.cells(self.lines[i])) for i in range(h + 2, e)]

    def upsert(self, title, key, values):
        """Atualiza a linha cuja 1ª coluna == key; cria se não existir. values: {indice: texto}."""
        h, e = self.table(title)
        ncols = len(self.cells(self.lines[h]))
        for i, c in self.rows(title):
            if c and c[0] == key:
                for idx, v in values.items():
                    c[idx] = v
                self.lines[i] = self.fmt(c)
                return
        c = [DASH] * ncols
        c[0] = key
        for idx, v in values.items():
            c[idx] = v
        placeholder = [i for i, r in self.rows(title) if r and r[0] == DASH]
        if placeholder:
            self.lines[placeholder[0]] = self.fmt(c)
        else:
            self.lines.insert(e, self.fmt(c))

    def remove(self, title, key):
        for i, c in self.rows(title):
            if c and c[0] == key:
                del self.lines[i]
                return True
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file")
    ap.add_argument("--dry-run", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show")
    sub.add_parser("status")
    p = sub.add_parser("next-id"); p.add_argument("--bump", action="store_true")
    p = sub.add_parser("task-set"); p.add_argument("task")
    for f in ("title", "status", "stage", "owner", "block"):
        p.add_argument("--" + f)
    p = sub.add_parser("queue"); p.add_argument("agent"); p.add_argument("--busy"); p.add_argument("--queue")
    p = sub.add_parser("lock"); p.add_argument("owner"); p.add_argument("--branch")
    p = sub.add_parser("waiting"); p.add_argument("op", choices=["add", "rm"]); p.add_argument("task"); p.add_argument("text", nargs="?", default="")
    p = sub.add_parser("done"); p.add_argument("task"); p.add_argument("--prs", default=DASH)
    a = ap.parse_args()

    b = Board(load(a.file))
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    if a.cmd == "show":
        print(b.text()); return
    if a.cmd == "status":
        real = lambda r: r and r[0] not in (DASH, "")
        print("Próximo ID:", next(l.strip() for l in b.lines[b.section("Próximo ID")[0] + 1:] if l.strip()))
        lk = b.rows("Lock do ambiente local")
        print("Lock local-env:", " · ".join(lk[0][1]) if lk else "?")
        for title in ("Em andamento", "Aguardando humano"):
            rs = [c for _, c in b.rows(title) if real(c)]
            print(f"{title}: " + ("—" if not rs else ""))
            for c in rs:
                print("  - " + " | ".join(x for x in c if x and x != DASH))
        qs = [c for _, c in b.rows("Fila por agente") if len(c) > 2 and (c[1] != DASH or c[2] != DASH)]
        print("Agentes ocupados/fila: " + ("todos livres" if not qs else ""))
        for c in qs:
            print(f"  - {c[0]}: ocupado com {c[1]}; fila {c[2]}")
        done = [c for _, c in b.rows("Concluídas") if real(c)]
        print(f"Concluídas: {len(done)}")
        return
    if a.cmd == "next-id":
        s, e = b.section("Próximo ID")
        idx = next(i for i in range(s + 1, e) if b.lines[i].strip())
        cur = b.lines[idx].strip()
        print(cur)
        if a.bump:
            n = int(re.search(r"(\d+)$", cur).group(1)) + 1
            b.lines[idx] = re.sub(r"\d+$", f"{n:03d}", cur)
            save(a.file, b.text(), a.dry_run)
        return
    if a.cmd == "task-set":
        vals = {}
        for f, idx in (("title", 1), ("status", 2), ("stage", 3), ("owner", 4), ("block", 5)):
            v = getattr(a, f)
            if v is not None:
                vals[idx] = v
        b.upsert("Em andamento", a.task, vals)
    elif a.cmd == "queue":
        vals = {}
        if a.busy is not None: vals[1] = a.busy
        if a.queue is not None: vals[2] = a.queue
        if not any(c and c[0] == a.agent for _, c in b.rows("Fila por agente")):
            sys.exit(f"Agente '{a.agent}' não está na tabela 'Fila por agente'.")
        b.upsert("Fila por agente", a.agent, vals)
    elif a.cmd == "lock":
        h, e = b.table("Lock do ambiente local")
        row = h + 2
        if a.owner.lower() == "livre" or a.owner.lower() == "free":
            b.lines[row] = b.fmt(["livre", DASH, DASH])
        else:
            b.lines[row] = b.fmt([a.owner, a.branch or DASH, now])
    elif a.cmd == "waiting":
        if a.op == "add":
            b.upsert("Aguardando humano", a.task, {1: a.text or DASH, 2: now})
        else:
            b.remove("Aguardando humano", a.task)
    elif a.cmd == "done":
        title = DASH
        for _, c in b.rows("Em andamento"):
            if c and c[0] == a.task:
                title = c[1]
        if not b.remove("Em andamento", a.task):
            sys.exit(f"{a.task} não está em 'Em andamento'.")
        b.remove("Aguardando humano", a.task)
        b.upsert("Concluídas", a.task, {1: title, 2: a.prs, 3: now.split(" ")[0]})
    save(a.file, b.text(), a.dry_run)


if __name__ == "__main__":
    main()
