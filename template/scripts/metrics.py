#!/usr/bin/env python3
"""Métricas de etapa da fábrica: registra início/fim de cada etapa e resume onde o tempo está indo.

Uso (Orchestrator):
  metrics.py log TASK-001 --stage prd|techspec|design|impl|qa|release|human [--track express|medio|full] --event start|end [--agent Forja] [--note "..."]
  metrics.py report [--task TASK-001] [--last N]

Grava em software-factory/evidence/metrics.tsv (uma linha por evento, fora dos repositórios de código).
`human` = tempo esperando aprovação/teste humano (separa o tempo da IA do tempo de espera).
"""
import argparse, collections, datetime, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACTORY = os.path.dirname(HERE)
FILE = os.path.join(FACTORY, "evidence", "metrics.tsv")
FMT = "%Y-%m-%d %H:%M:%S"


def rows():
    if not os.path.exists(FILE):
        return []
    out = []
    for ln in open(FILE, encoding="utf-8"):
        p = ln.rstrip("\n").split("\t")
        if len(p) >= 5 and p[0] != "ts":
            out.append(dict(ts=datetime.datetime.strptime(p[0], FMT), task=p[1], stage=p[2], event=p[3], track=p[4],
                            agent=p[5] if len(p) > 5 else "", note=p[6] if len(p) > 6 else ""))
    return out


def fmt(sec):
    sec = int(sec)
    return f"{sec // 3600}h{(sec % 3600) // 60:02d}m" if sec >= 3600 else f"{sec // 60}m{sec % 60:02d}s"


def spans(rs):
    """Pareia start/end por (task, stage). Retorna lista de (task, stage, track, agent, segundos)."""
    open_ = {}
    out = []
    for r in sorted(rs, key=lambda x: x["ts"]):
        k = (r["task"], r["stage"])
        if r["event"] == "start":
            open_[k] = r
        elif r["event"] == "end" and k in open_:
            s = open_.pop(k)
            out.append((r["task"], r["stage"], s["track"] or r["track"], s["agent"] or r["agent"], (r["ts"] - s["ts"]).total_seconds()))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("log"); p.add_argument("task"); p.add_argument("--stage", required=True)
    p.add_argument("--event", required=True, choices=["start", "end"]); p.add_argument("--track", default="")
    p.add_argument("--agent", default=""); p.add_argument("--note", default="")
    p = sub.add_parser("report"); p.add_argument("--task"); p.add_argument("--last", type=int, default=0)
    a = ap.parse_args()

    if a.cmd == "log":
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        new = not os.path.exists(FILE)
        with open(FILE, "a", encoding="utf-8") as f:
            if new:
                f.write("ts\ttask\tstage\tevent\ttrack\tagent\tnote\n")
            f.write("\t".join([datetime.datetime.now().strftime(FMT), a.task, a.stage, a.event, a.track, a.agent, a.note.replace("\t", " ")]) + "\n")
        return

    rs = rows()
    if a.task:
        rs = [r for r in rs if r["task"] == a.task]
    elif a.last:
        keep = list(dict.fromkeys(r["task"] for r in sorted(rs, key=lambda x: x["ts"])))[-a.last:]
        rs = [r for r in rs if r["task"] in keep]
    sp = spans(rs)
    if not sp:
        print("Sem etapas fechadas ainda (use metrics.py log ... start/end)."); return

    print("== Por tarefa")
    by_task = collections.defaultdict(list)
    for t, st, tr, ag, s in sp:
        by_task[t].append((st, tr, s))
    for t, items in by_task.items():
        ai = sum(s for st, tr, s in items if st != "human")
        hu = sum(s for st, tr, s in items if st == "human")
        track = next((tr for st, tr, s in items if tr), "?")
        print(f"{t} [{track}] IA {fmt(ai)} · espera humana {fmt(hu)} · " + ", ".join(f"{st} {fmt(s)}" for st, tr, s in items))

    print("\n== Média por etapa (todas as tarefas listadas)")
    agg = collections.defaultdict(list)
    for t, st, tr, ag, s in sp:
        agg[st].append(s)
    tot = sum(sum(v) for k, v in agg.items() if k != "human") or 1
    for st, v in sorted(agg.items(), key=lambda kv: -sum(kv[1])):
        share = "" if st == "human" else f" · {100 * sum(v) / tot:.0f}% do tempo de IA"
        print(f"{st:10s} n={len(v)} média {fmt(sum(v) / len(v))} total {fmt(sum(v))}{share}")

    print("\n== Média por trilha (tempo de IA por tarefa)")
    trk = collections.defaultdict(lambda: collections.defaultdict(float))
    for t, st, tr, ag, s in sp:
        if st != "human":
            trk[tr or "?"][t] += s
    for tr, d in trk.items():
        print(f"{tr:8s} {len(d)} tarefa(s) · média {fmt(sum(d.values()) / len(d))}")


if __name__ == "__main__":
    main()
