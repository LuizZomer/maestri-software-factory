#!/usr/bin/env python3
"""Controle do lote do /agents-loop: fila, dependências, verificação e estado. Não chama agentes: só decide e confere.

Rode de dentro do workspace (acha software-factory/factory.conf subindo as pastas):
  loop.py new "Nome da task"                  cria <TASKS_DIR>/NNN - Nome da task/ com os modelos
  loop.py check [001 002 ...]                 confere se as tasks estão prontas para o loop
  loop.py base                                roda a verificação de cada projeto na branch base, antes do lote
  loop.py init 001 002 ... [--ok 000]         abre o lote (--ok: dependência de fora do lote já mergeada)
  loop.py next                                devolve a próxima task (ou a que está em andamento)
  loop.py open TASK-001                       cria o fichário da task no Maestri e conecta os agentes
  loop.py gate TASK-001                       confere a task inteira, depois de todas as microtasks
  loop.py qa TASK-001 aprovado --ca 7/7 [--humano CA-05]
  loop.py reject TASK-001 "motivo"            QA reprovou a task: conta o ciclo
  loop.py block TASK-001 "motivo"             bloqueia a task e as que dependem dela
  loop.py deliver TASK-001 --pr repo=URL [--pr outro=URL]
  loop.py judge aprovado|reprovado "resumo"   veredito do conjunto
  loop.py status | goal [--turnos N]
  loop.py close [--forcar "motivo"]           encerra o lote
  loop.py merged TASK-001                     confere os PRs no GitHub e marca a task como mergeada

REPOS e BASE_BRANCH vêm do factory.conf; o resto, de software-factory/loop/loop.conf (TASKS_DIR, LOOP_MAX, LOOP_CICLOS, SKILL_PROJETO,
PROTEGIDOS, VIGIADOS).
Este script não conhece linguagem nem framework: a verificação é o scripts/verificar.sh da skill de cada projeto.
Estado em software-factory/loop/LOTE-NN.json. Códigos: 0 OK, 1 falha ou pendência, 2 uso, 3 task bloqueada.
"""
import argparse, datetime, glob, hashlib, json, os, re, shutil, signal, subprocess, sys, unicodedata

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)      # saída cortada por `| head` não vira erro

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PEND, AND, ENT, BLO = "PENDENTE", "EM_ANDAMENTO", "ENTREGUE", "BLOQUEADA"
MAX_GATES = 6          # verificações reprovadas na mesma task antes de bloquear
MAX_JUIZ = 2           # vezes que o juiz pode reprovar e gerar ajuste de integração
NOTAS = [("00-TASK", "slate"), ("05-IMPLEMENTATION", "orange"), ("06-QA-REPORT", "#C0392B"), ("07-RELEASE", "yellow"),
         ("08-MANUAL-TEST", "#16A085")]
AGENTES = ["Forja", "Vigia", "Farol"]


def die(msg, code=1):
    print(msg)
    sys.exit(code)


def find_factory():
    d = os.getcwd()
    while True:
        if os.path.isfile(os.path.join(d, "software-factory", "factory.conf")):
            return os.path.join(d, "software-factory")
        if os.path.dirname(d) == d:
            die("Não achei software-factory/factory.conf daqui para cima. Rode dentro do workspace da fábrica.", 2)
        d = os.path.dirname(d)


def conf(path):
    out = {}
    if os.path.exists(path):
        for ln in open(path, encoding="utf-8"):
            m = re.match(r'^([A-Z_]+)="?(.*?)"?\s*(#.*)?$', ln.strip())
            if m:
                out[m.group(1)] = m.group(2)
    return out


if len(sys.argv) > 1 and not {"-h", "--help"} & set(sys.argv[1:]):
    FACTORY = find_factory()
else:
    FACTORY = os.getcwd()
ROOT = os.path.dirname(FACTORY)
LOOP = os.path.join(FACTORY, "loop")
C = {**conf(os.path.join(FACTORY, "factory.conf")), **conf(os.path.join(LOOP, "loop.conf"))}
BASE = C.get("BASE_BRANCH") or "develop"
REPOS = {os.path.basename(r.rstrip("/")): r.rstrip("/") for r in C.get("REPOS", "").split()}
TASKS = os.path.normpath(os.path.join(ROOT, C.get("TASKS_DIR") or "docs/tasks"))
SKILL_PROJ = (C.get("SKILL_PROJETO") or ".claude/skills/projeto").strip("/")
LOTE_MAX = int(C.get("LOOP_MAX") or 4)
CICLOS = int(C.get("LOOP_CICLOS") or 3)
# Regras do próprio loop: a branch da task não pode mudá-las. PROTEGIDOS soma a estes; não substitui.
PROTEGIDOS = ["**/.agents/**", "**/.claude/**", "**/AGENTS.md", "**/CLAUDE.md"] + (C.get("PROTEGIDOS") or "").split()
VIGIADOS = (C.get("VIGIADOS") or "").split()      # mudança permitida, mas o Vigia precisa conferir


def git(repo, *args, check=False):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "-C", repo, *args], capture_output=True, text=True)
    if check and r.returncode:
        die(f"git {' '.join(args)} falhou em {repo}: {r.stderr.strip()}")
    return r.stdout.strip() if r.returncode == 0 else ""


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def slug(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40].strip("-") or "task"


def tid(x):
    m = re.fullmatch(r"(?:TASK-)?0*(\d+)", x.strip(), re.I)
    if m:
        return f"TASK-{int(m.group(1)):03d}"
    if re.fullmatch(r"INT-\d+-\d+", x.strip(), re.I):
        return x.strip().upper()
    die(f"Identificador inválido: {x}", 2)


def caminho_real(repo, ref, path):
    """Segue os links simbólicos de `path` como estão em `ref`. Devolve os links do caminho e o destino final."""
    achados, feito, resto = [], [], path.split("/")
    for _ in range(100):
        if not resto:
            break
        parte = resto.pop(0)
        if parte in ("", "."):
            continue
        if parte == "..":
            if not feito:
                die(f"{path}: o link aponta para fora do repositório {repo}.")
            feito.pop()
            continue
        atual = "/".join(feito + [parte])
        if git(repo, "ls-tree", ref, "--", atual).startswith("120000 "):
            destino = git(repo, "cat-file", "blob", f"{ref}:{atual}", check=True)
            if destino.startswith("/"):
                die(f"{path}: o link {atual} é absoluto; use um link relativo para o loop conseguir protegê-lo.")
            achados.append(atual)
            resto = destino.split("/") + resto
        else:
            feito.append(parte)
    else:
        die(f"{path}: links simbólicos em círculo.")
    return achados + ["/".join(feito)]


def alterados(repo, base, head, pathspecs):
    """Arquivos que mudaram entre os commits. Falha do git derruba o gate em vez de passar como 'nada mudou'."""
    if not pathspecs:
        return []
    return git(repo, "diff", "--name-only", "--no-renames", base, head, "--", *pathspecs, check=True).splitlines()


# ---------------------------------------------------------------- pastas de task

def folders():
    """{TASK-NNN: (pasta, nome)} a partir de 'NNN - nome' (aceita 'task-1 - nome')."""
    out = {}
    if not os.path.isdir(TASKS):
        return out
    for d in sorted(os.listdir(TASKS)):
        m = re.match(r"^(?:task[-_ ]?)?0*(\d+)\s*[-–—]\s*(.+)$", d, re.I)
        if m and os.path.isdir(os.path.join(TASKS, d)):
            t = f"TASK-{int(m.group(1)):03d}"
            if t in out:
                die(f"Duas pastas com o mesmo número ({t}): '{os.path.basename(out[t][0])}' e '{d}'.")
            out[t] = (os.path.join(TASKS, d), m.group(2).strip())
    return out


def find(folder, *names):
    for n in names:
        p = os.path.join(folder, n)
        if os.path.isfile(p):
            return p
    return None


def front(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {}
    for ln in (m.group(1).splitlines() if m else []):
        k = re.match(r"^(\w+):\s*(.*?)\s*(?:\s#.*)?$", ln)
        if k:
            v = k.group(2).strip()
            if v.startswith("["):
                v = [x.strip().strip("\"'") for x in v.strip("[]").split(",") if x.strip()]
            out[k.group(1)] = v.strip("\"'") if isinstance(v, str) else v
    return out


def as_list(v):
    return v if isinstance(v, list) else [x for x in re.split(r"[,\s]+", v or "") if x]


def visible(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def spec(t, folder):
    """Lê a pasta e devolve (dados, problemas)."""
    bad, data = [], {}
    files = {"prd": find(folder, "prd.md", "spec.md"), "techspec": find(folder, "techspec.md"),
             "microtasks": find(folder, "microtasks.md", "tasks.md")}
    for k, p in files.items():
        if not p:
            bad.append(f"falta {k}.md")
    if bad:
        return data, bad
    txt = {k: visible(open(p, encoding="utf-8").read()) for k, p in files.items()}
    fm = front(txt["prd"])
    for k in ("prd", "techspec"):
        if front(txt[k]).get("status", "").lower() not in ("aprovado", "aprovada", "approved"):
            bad.append(f"{k}.md não está com 'status: aprovado'")
    for k, s in txt.items():
        n = len(re.findall(r"\[PENDENTE\]", s))
        if n:
            bad.append(f"{k}.md tem {n} ponto(s) [PENDENTE]")
    ui = str(fm.get("ui", "")).lower()
    if ui not in ("sim", "não", "nao"):
        bad.append("prd.md sem 'ui: sim' ou 'ui: não' no cabeçalho")
    ui = ui == "sim"
    if ui:
        files["design"] = find(folder, "design.md")
        if not files["design"]:
            del files["design"]
            bad.append("falta design.md (o prd.md diz 'ui: sim')")
        else:
            txt["design"] = visible(open(files["design"], encoding="utf-8").read())
            if front(txt["design"]).get("status", "").lower() not in ("aprovado", "aprovada", "approved"):
                bad.append("design.md não está com 'status: aprovado'")
            if "[PENDENTE]" in txt["design"]:
                bad.append("design.md tem ponto(s) [PENDENTE]")
    cas, humano = {}, []
    for m in re.finditer(r"^\s*-\s*(?:\[[ xX]\]\s*)?(CA-\d+)\b(.*)$", txt["prd"], re.M):
        if m.group(1) in cas:
            bad.append(f"{m.group(1)} repetido no prd.md")
        cas[m.group(1)] = m.group(2)
        if "[humano]" in m.group(2).lower():
            humano.append(m.group(1))
        if "…" in m.group(2) or not m.group(2).strip(" —-:"):
            bad.append(f"{m.group(1)} ainda está com o texto do modelo")
    if not cas:
        bad.append("prd.md sem critérios de aceitação (linhas '- [ ] CA-01 — ...')")
    if "design" in txt:
        citados = set(re.findall(r"CA-\d+", txt["design"]))
        if not citados:
            bad.append("design.md não liga nenhuma tela a um CA")
        for r in sorted(citados - set(cas)):
            bad.append(f"design.md cita {r}, que não existe no prd.md")
    tks, covered = [], set()
    for m in re.finditer(r"^\s*-\s*\[[ xX]\]\s*(TK-\d+)\b(.*)$", txt["microtasks"], re.M):
        refs = re.findall(r"CA-\d+", m.group(2))
        if m.group(1) in tks:
            bad.append(f"{m.group(1)} repetida no microtasks.md")
        tks.append(m.group(1))
        covered |= set(refs)
        for r in refs:
            if r not in cas:
                bad.append(f"{m.group(1)} cita {r}, que não existe no prd.md")
        if "…" in m.group(2):
            bad.append(f"{m.group(1)} ainda está com o texto do modelo")
    if not tks:
        bad.append("microtasks.md sem itens '- [ ] TK-01 (CA-01) ...'")
    for ca in cas:
        if ca not in covered:
            bad.append(f"{ca} sem microtask que o atenda")
    repos = as_list(fm.get("repos"))
    for r in repos:
        if r not in REPOS:
            bad.append(f"repositório '{r}' não está em REPOS do factory.conf")
    if not repos and len(REPOS) == 1:
        repos = list(REPOS)
    if not repos:
        bad.append("prd.md sem 'repos: [...]' no cabeçalho")
    sha = hashlib.sha1("".join(open(p, encoding="utf-8").read() for p in files.values()).encode()).hexdigest()[:12]
    data = {"deps": [tid(d) for d in as_list(fm.get("depende_de"))], "repos": repos, "cas": sorted(cas), "humano": humano,
            "tks": tks, "ui": ui, "sha": sha}
    return data, bad


# ---------------------------------------------------------------- estado

def lotes():
    return sorted(glob.glob(os.path.join(LOOP, "LOTE-*.json")))


def load(required=True):
    for p in reversed(lotes()):
        st = json.load(open(p, encoding="utf-8"))
        if not st["encerrado"]:
            return st
    if required:
        die("Nenhum lote aberto. Use: loop.py init 001 002 ...")
    return None


def save(st):
    os.makedirs(LOOP, exist_ok=True)
    p = os.path.join(LOOP, st["id"] + ".json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def get(st, t):
    t = tid(t)
    for x in st["tasks"]:
        if x["id"] == t:
            return x
    die(f"{t} não está no {st['id']}.")


def active(st, t):
    x = get(st, t)
    if x["status"] != AND:
        die(f"{x['id']} está {x['status']}, não EM_ANDAMENTO.")
    return x


def heads(x):
    """{repo: commit} das branches da task que existem."""
    out = {}
    for r in x["repos"] or REPOS:
        h = git(REPOS[r], "rev-parse", "--verify", "-q", "refs/heads/" + x["branch"])
        if h:
            out[r] = h
    return out


def block(st, x, why):
    x["status"], x["motivo"] = BLO, why
    print(f"BLOQUEADA: {x['id']} · {why}")
    for y in st["tasks"]:
        if y["status"] == PEND and x["id"] in y["deps"]:
            block(st, y, f"depende de {x['id']}, que foi bloqueada")


def merged_before():
    return {x["id"] for p in lotes() for x in json.load(open(p, encoding="utf-8"))["tasks"] if x.get("mergeada")}


# ---------------------------------------------------------------- comandos

def cmd_new(a):
    fs = folders()
    n = max([int(t[5:]) for t in fs] or [0]) + 1
    name = re.sub(r'[\\/:*?"<>|]+', " ", a.nome).strip()
    d = os.path.join(TASKS, f"{n:03d} - {name}")
    src = os.path.join(SKILL, "templates", "task")
    os.makedirs(d)
    for f in sorted(os.listdir(src)):
        s = open(os.path.join(src, f), encoding="utf-8").read()
        open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace("TASK-XXX", f"TASK-{n:03d}").replace("<título curto>", name))
    print(f"TASK-{n:03d}: {d}")


def cmd_check(a, ids=None):
    fs = folders()
    ids = ids or [tid(i) for i in a.ids] or list(fs)
    if not ids:
        die(f"Nenhuma pasta 'NNN - nome' em {TASKS}.")
    ok, out = True, {}
    for t in ids:
        if t not in fs:
            print(f"FALHA {t}: não achei a pasta em {TASKS}")
            ok = False
            continue
        data, bad = spec(t, fs[t][0])
        if bad:
            ok = False
            print(f"FALHA {t} ({fs[t][1]}):")
            for b in bad:
                print(f"  - {b}")
        else:
            dep = ", ".join(data["deps"]) or "nada"
            print(f"ok    {t} ({fs[t][1]}): {len(data['tks'])} microtasks, {len(data['cas'])} CAs, depende de {dep}")
            top = git(fs[t][0], "rev-parse", "--show-toplevel")
            if top and git(fs[t][0], "status", "--porcelain", "--", "."):
                print("  aviso: a pasta tem mudanças sem commit; commite a spec antes do loop")
        out[t] = data
    if not ok:
        print("RESULTADO: FALHA")
        if ids is not None and getattr(a, "cmd", "") == "check":
            sys.exit(1)
    elif getattr(a, "cmd", "") == "check":
        print("RESULTADO: OK")
    return ok, out


def verificar(name, tree, base, task):
    """Roda o verificar.sh da skill do projeto na worktree. Devolve (ok, problema)."""
    script = os.path.join(tree, SKILL_PROJ, "scripts", "verificar.sh")
    if not os.path.isfile(script):
        return False, f"{name}: não existe {SKILL_PROJ}/scripts/verificar.sh (crie com `/agents-loop setup`)"
    d = os.path.join(FACTORY, "evidence", task, "loop")
    os.makedirs(d, exist_ok=True)
    log = os.path.join(d, name + ".log")
    r = subprocess.run(["bash", script], cwd=tree, env={**os.environ, "LOOP_BASE": base, "LOOP_TASK": task},
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    open(log, "w", encoding="utf-8").write(r.stdout)
    lines = r.stdout.strip().splitlines()
    for ln in lines if len(lines) <= 20 else [l for l in lines[:-15] if l.startswith("ATENÇÃO")] + lines[-15:]:
        print("    " + ln)
    print(f"  verificação {name}: {'OK' if r.returncode == 0 else f'FALHA (exit {r.returncode})'} · log {log}")
    return r.returncode == 0, f"{name}: a verificação do projeto falhou (exit {r.returncode})"


def base_ok():
    p = os.path.join(LOOP, "base.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def cmd_base(a):
    done, ok = {}, True
    for n, r in REPOS.items():
        git(r, "fetch", "-q", "origin")
        h = git(r, "rev-parse", "--verify", "-q", f"origin/{BASE}")
        if not h:
            die(f"{n}: origin/{BASE} não existe.")
        tree = r + "--loop-base"
        git(r, "worktree", "remove", "--force", tree)
        git(r, "worktree", "add", "--detach", tree, h, check=True)
        try:
            good, why = verificar(n, tree, f"origin/{BASE}", "base")
        finally:
            git(r, "worktree", "remove", "--force", tree)
        if good:
            done[n] = h
        else:
            ok = False
            print(f"  FALHA {why}")
    os.makedirs(LOOP, exist_ok=True)
    json.dump(done, open(os.path.join(LOOP, "base.json"), "w", encoding="utf-8"))
    print("BASE: " + ("OK" if ok else "FALHA"))
    sys.exit(0 if ok else 1)


def cmd_init(a):
    if load(False):
        die(f"Já existe um lote aberto ({load()['id']}). Continue com `loop.py next` ou encerre com `loop.py close`.")
    if not REPOS:
        die("REPOS vazio no factory.conf.")
    ids = list(dict.fromkeys(tid(i) for i in a.ids))
    if len(ids) > LOTE_MAX:
        die(f"{len(ids)} tasks; o máximo por lote é {LOTE_MAX} (LOOP_MAX no factory.conf). Divida em lotes.")
    ok, data = cmd_check(a, ids)
    if not ok:
        die("Lote não aberto: corrija as specs.")
    fora = merged_before() | {tid(i) for i in a.ok}
    for t in ids:
        for d in data[t]["deps"]:
            if d not in ids and d not in fora:
                die(f"{t} depende de {d}, que não está no lote nem consta como mergeada. Inclua no lote ou, se já foi mergeada, use --ok {d}.")
    order, left = [], list(ids)
    while left:
        free = [t for t in left if all(d in order or d not in ids for d in data[t]["deps"])]
        if not free:
            die("Dependência circular entre: " + ", ".join(left))
        order.append(free[0])
        left.remove(free[0])
    for n, r in REPOS.items():
        if not git(r, "rev-parse", "--git-dir"):
            die(f"{r} não é um repositório git.")
        git(r, "fetch", "-q", "origin")
        if not git(r, "rev-parse", "--verify", "-q", f"origin/{BASE}"):
            die(f"{n}: origin/{BASE} não existe.")
    usados = {r for t in ids for r in data[t]["repos"]}
    velha = [n for n in REPOS if n in usados and base_ok().get(n) != git(REPOS[n], "rev-parse", f"origin/{BASE}")]
    if velha:
        die(f"A branch base ainda não foi verificada no commit atual: {', '.join(velha)}. Rode `loop.py base`.")
    fs = folders()
    st = {"id": f"LOTE-{len(lotes()) + 1:02d}", "aberto": now(), "encerrado": False, "juiz": [], "tasks": []}
    for t in order:
        x = {"id": t, "titulo": fs[t][1], "dir": fs[t][0], "branch": f"feat/{t}-{slug(fs[t][1])}", "status": PEND,
             "base": {}, "ciclos": 0, "gates": 0, "verif": {}, "gate": {}, "qa": None, "prs": {}, "motivo": "", **data[t]}
        for r in x["repos"]:
            if git(REPOS[r], "rev-parse", "--verify", "-q", "refs/heads/" + x["branch"]):
                die(f"{r}: a branch {x['branch']} já existe. Remova ou renomeie antes de abrir o lote.")
        st["tasks"].append(x)
    save(st)
    dest = os.path.join(LOOP, "instrucoes")      # cópia que os agentes leem; vale para este lote
    os.makedirs(dest, exist_ok=True)
    for f in glob.glob(os.path.join(SKILL, "instrucoes", "*.md")) + [os.path.join(SKILL, "templates", "PR.md")]:
        shutil.copy(f, dest)
    print(f"{st['id']} aberto. Ordem: " + " -> ".join(order))


def cmd_next(a):
    st = load()
    x = next((y for y in st["tasks"] if y["status"] == AND), None)
    novo = x is None
    if novo:
        x = next((y for y in st["tasks"] if y["status"] == PEND), None)
        if x is None:
            print("NENHUMA PENDENTE. " + ("Chame o juiz do lote." if precisa_juiz(st) else "Encerre com `loop.py close`."))
            return
        for r in x["repos"] or REPOS:       # PR empilhado: parte da última entrega do lote naquele repositório
            x["base"][r] = next((y["branch"] for y in reversed(st["tasks"]) if y["status"] == ENT and r in y["prs"]), BASE)
        x["status"], x["inicio"] = AND, now()
        # a entrega mais recente precisa ficar por último na lista para o empilhamento seguinte
        st["tasks"].remove(x)
        pos = max([i for i, y in enumerate(st["tasks"]) if y["status"] in (ENT, BLO)] or [-1]) + 1
        st["tasks"].insert(pos, x)
        save(st)
    print(f"{'PRÓXIMA' if novo else 'RETOMAR'}: {x['id']} · {x['titulo']}")
    print(f"  spec: {x['dir'] or '(ajuste de integração: ver motivo abaixo)'}")
    print(f"  branch: {x['branch']}")
    for r, b in x["base"].items():
        print(f"  repo {r}: {REPOS[r]} · base {b}")
    print(f"  microtasks: {', '.join(x['tks']) or '-'} · ciclo de QA {x['ciclos']}/{CICLOS}")
    if x["motivo"]:
        print(f"  motivo/apontamentos: {x['motivo']}")
    if novo:
        print(f"  abrir: loop.py open {x['id']}")


def cmd_open(a):
    st = load()
    x = active(st, a.task)
    bases = ", ".join(f"{r}={b}" for r, b in x["base"].items())
    decl = []
    for nome, cor in NOTAS:
        p = os.path.join(FACTORY, "templates", nome + ".md")
        if not os.path.isfile(p):
            die(f"Falta o modelo {p}.")
        t = open(p, encoding="utf-8").read().replace("TASK-XXX", x["id"])
        if nome == "00-TASK":
            t = t.replace("<título curto>", x["titulo"]).replace('title: ""', f'title: "{x["titulo"]}"')
            t = re.sub(r'source: ""[^\n]*', f'source: "{st["id"]}"', t)
            t = re.sub(r"repos: \[\][^\n]*", "repos: [" + ", ".join(x["base"]) + "]", t)
            t = re.sub(r"base_branch: \S+", f'base_branch: "{bases}"', t)
            t = re.sub(r'work_branch: ""[^\n]*', f'work_branch: "{x["branch"]}"', t)
            t = t.replace("status: CREATED", f'track: loop\nspec_dir: "{x["dir"]}"\nstatus: IMPLEMENTATION_IN_PROGRESS')
            for k, v in (("prd", "done"), ("techspec", "done"), ("design", "done" if x.get("ui") else "skipped"), ("implementation", "in_progress")):
                t = t.replace(f"  {k}: pending", f"  {k}: {v}", 1)
            log = "\n".join(f'  - {{stage: {k}, by: humano, at: "{st["aberto"]}", note: "{v}"}}' for k, v in (
                ("prd", "aprovado em prd.md" + (", design.md" if x.get("ui") else "") + " e techspec.md"),
                ("qa", f"confirmação dispensada pelo humano para o {st['id']}: vale o APPROVED do Vigia"),
                ("release", f"push e PR autorizados pelo humano para o {st['id']}; merge não")))
            t = re.sub(r"approvals_log: \[\][^\n]*", lambda m: "approvals_log:\n" + log, t)
            pedido = (f"Especificação aprovada em `{x['dir']}/` (prd.md, {'design.md, ' if x.get('ui') else ''}techspec.md, microtasks.md). Só leitura." if x["dir"]
                      else f"Ajuste de integração pedido pelo juiz do lote:\n\n{x['motivo']}")
            t = t.replace("<texto literal do pedido>", pedido + "\n\nModo loop: as instruções de `software-factory/loop/instrucoes/` "
                          "valem sobre o fluxo normal do papel.")
        decl.append(["maestri", "note", "create", t, "--name", f"{x['id']}-{nome}", "--stack", x["id"], "--color", cor])
    decl += [["maestri", "connect", x["id"], ag] for ag in AGENTES]
    bad = 0
    for c in decl:
        try:
            r = subprocess.run(c, capture_output=True, text=True)
        except FileNotFoundError:
            die("Comando `maestri` não encontrado. Rode no terminal do Orchestrator.")
        if r.returncode:
            bad += 1
            print(f"  FALHA {' '.join(c[:3])[:60]}: {(r.stderr or r.stdout).strip()}")
    print(f"FICHÁRIO {x['id']}: {len(NOTAS)} notas, {len(AGENTES)} agentes conectados, {bad} falha(s).")
    sys.exit(1 if bad else 0)


def cmd_gate(a):
    st = load()
    x = active(st, a.task)
    bad, hs, log = [], heads(x), ""
    if x["dir"]:
        data, probs = spec(x["id"], x["dir"])
        if probs or data.get("sha") != x["sha"]:
            bad.append("a especificação mudou depois do início do lote")
        for r in x["repos"]:
            if r not in hs:
                bad.append(f"{r}: a branch {x['branch']} não existe")
    if not hs:
        bad.append("nenhuma branch da task encontrada")
    for r, h in hs.items():
        repo, b = REPOS[r], x["base"][r]
        base = b if git(repo, "rev-parse", "--verify", "-q", "refs/heads/" + b) and b != BASE else f"origin/{b}"
        if not git(repo, "rev-list", "--count", f"{base}..{h}").strip("0"):
            bad.append(f"{r}: nenhum commit à frente de {base}")
            continue
        if git(repo, "merge-base", base, h) != git(repo, "rev-parse", base):
            bad.append(f"{r}: a branch não contém {base}")
        log += git(repo, "log", "--format=%s%n%b", f"{base}..{h}") + "\n"
        rel = os.path.relpath(TASKS, git(repo, "rev-parse", "--show-toplevel") or repo)
        if not rel.startswith("..") and git(repo, "diff", "--name-only", base, h, "--", rel):
            bad.append(f"{r}: a branch altera {rel} (a especificação é só leitura no loop)")
        regras = [f":(literal){p}" for p in caminho_real(repo, base, SKILL_PROJ)] + [f":(glob){p}" for p in PROTEGIDOS]
        mexeu = alterados(repo, base, h, regras)
        if mexeu:
            bad.append(f"{r}: a branch altera regras do loop, que não mudam durante o lote: {', '.join(mexeu[:5])}"
                       + (f" e mais {len(mexeu) - 5}" if len(mexeu) > 5 else ""))
            continue        # não roda uma verificação que a própria branch pode ter afrouxado
        for f in alterados(repo, base, h, [f":(glob){p}" for p in VIGIADOS]):
            print(f"    ATENÇÃO {r}: {f} mudou; confira se a mudança não afrouxa a verificação")
        tree = None
        cur = None
        for ln in git(repo, "worktree", "list", "--porcelain").splitlines():
            if ln.startswith("worktree "):
                cur = ln[9:]
            elif ln == "branch refs/heads/" + x["branch"]:
                tree = cur
        if not tree:
            bad.append(f"{r}: a branch não está aberta em nenhuma worktree")
            continue
        if git(tree, "status", "--porcelain"):
            bad.append(f"{r}: há mudanças sem commit em {tree}")
            continue
        if x["verif"].get(r) == h:
            print(f"  verificação {r}: já passou neste commit")
            continue
        good, why = verificar(r, tree, base, x["id"])
        if good:
            x["verif"][r] = h
        else:
            bad.append(why)
    for tk in x["tks"]:
        if not re.search(rf"\b{tk}\b", log):
            bad.append(f"{tk} ainda não foi feita (nenhum commit a cita)")
    if bad:
        x["gates"] += 1
        x["gate"] = {}
        for b in bad:
            print(f"  FALHA {b}")
        print(f"GATE {x['id']}: FALHA ({x['gates']}/{MAX_GATES})")
        if x["gates"] >= MAX_GATES:
            block(st, x, f"{MAX_GATES} gates reprovados; último: {bad[0]}")
        save(st)
        sys.exit(3 if x["status"] == BLO else 1)
    x["gate"] = hs
    save(st)
    print(f"GATE {x['id']}: OK · " + ", ".join(f"{r}@{h[:8]}" for r, h in hs.items()))


def cmd_qa(a):
    st = load()
    x = active(st, a.task)
    if not x["gate"] or x["gate"] != heads(x):
        die("A task mudou depois da última verificação (ou ainda não passou). Rode `loop.py gate` antes de registrar o QA.")
    m = re.fullmatch(r"(\d+)/(\d+)", a.ca or "")
    humano = sorted(set(re.findall(r"CA-\d+", " ".join(a.humano or []))))
    if x["dir"]:
        extra = [c for c in humano if c not in x["humano"]]
        if extra:
            die(f"{', '.join(extra)} não está marcado [humano] no prd.md: precisa ser testado pelo Vigia ou a task é bloqueada.")
        if not m or int(m.group(2)) != len(x["cas"]) or int(m.group(1)) + len(humano) != len(x["cas"]):
            die(f"A conta não fecha: o PRD tem {len(x['cas'])} CAs. Informe --ca <atendidos>/{len(x['cas'])} e, se houver, --humano com os que faltam.")
    x["qa"] = {"heads": x["gate"], "ca": a.ca or "-", "humano": humano, "em": now()}
    save(st)
    print(f"QA {x['id']}: APROVADO · {a.ca or '-'} CAs" + (f" · para o humano: {', '.join(humano)}" if humano else ""))


def cmd_reject(a):
    st = load()
    x = active(st, a.task)
    x["qa"], x["gate"], x["motivo"] = None, {}, a.motivo
    if x["ciclos"] >= CICLOS:
        block(st, x, f"{CICLOS} ciclos de correção esgotados; último: {a.motivo}")
        save(st)
        sys.exit(3)
    x["ciclos"] += 1
    save(st)
    print(f"CORREÇÃO AUTORIZADA: {x['id']} · ciclo {x['ciclos']}/{CICLOS}")


def cmd_block(a):
    st = load()
    x = get(st, a.task)
    if x["status"] not in (PEND, AND):
        die(f"{x['id']} já está {x['status']}.")
    block(st, x, a.motivo)
    save(st)


def cmd_deliver(a):
    st = load()
    x = active(st, a.task)
    h = heads(x)
    if not x["qa"] or x["qa"]["heads"] != h:
        die("A task mudou depois do QA (ou ainda não foi aprovada). Rode gate e QA de novo.")
    prs = dict(p.split("=", 1) for p in a.pr if "=" in p)
    falta = [r for r in h if not re.match(r"https?://", prs.get(r, ""))]
    if falta:
        die("Falta o link do PR de: " + ", ".join(falta) + " (use --pr repo=URL)")
    for r, c in h.items():
        if git(REPOS[r], "rev-parse", "--verify", "-q", "refs/remotes/origin/" + x["branch"]) != c:
            die(f"{r}: o commit validado {c[:8]} não está em origin/{x['branch']}. Faça o push.")
    x["prs"], x["status"], x["motivo"], x["fim"] = {r: prs[r] for r in h}, ENT, "", now()
    save(st)
    print(f"ENTREGUE: {x['id']} · " + " ".join(x["prs"].values()))


def precisa_juiz(st):
    if any(x["status"] in (PEND, AND) for x in st["tasks"]) or not any(x["status"] == ENT for x in st["tasks"]):
        return False
    return not st["juiz"] or (st["juiz"][-1]["veredito"] == "reprovado" and not st["juiz"][-1].get("final"))


def cmd_judge(a):
    st = load()
    if not precisa_juiz(st):
        die("O juiz só entra quando não há task pendente e existe entrega ainda não julgada.")
    j = {"veredito": a.veredito, "resumo": a.resumo, "em": now()}
    st["juiz"].append(j)
    if a.veredito == "reprovado":
        n = sum(1 for v in st["juiz"] if v["veredito"] == "reprovado")
        if n <= MAX_JUIZ:
            i = f"INT-{int(st['id'][5:]):02d}-{n}"
            st["tasks"].append({"id": i, "titulo": "Ajustes de integração do lote", "dir": "", "branch": f"fix/{i}-integracao", "status": PEND,
                                "deps": [], "repos": [], "cas": [], "humano": [], "tks": [], "sha": "", "base": {}, "ciclos": 0, "gates": 0,
                                "verif": {}, "gate": {}, "qa": None, "prs": {}, "motivo": a.resumo})
            print(f"JUIZ: REPROVADO ({n}/{MAX_JUIZ}). Criada {i}: siga com `loop.py next`.")
        else:
            j["final"] = True
            print("JUIZ: REPROVADO em definitivo. Encerre o lote e leve os motivos ao humano.")
    else:
        print("JUIZ: APROVADO. Encerre com `loop.py close`.")
    save(st)


def show(st):
    n = {s: sum(1 for x in st["tasks"] if x["status"] == s) for s in (ENT, BLO, PEND, AND)}
    print(f"STATUS DO LOOP · {st['id']} · {now()}")
    for x in st["tasks"]:
        d = " ".join(x["prs"].values()) if x["status"] == ENT else x["motivo"]
        ca = f" · QA {x['qa']['ca']}" + (f" (humano: {', '.join(x['qa']['humano'])})" if x["qa"]["humano"] else "") if x["qa"] else ""
        print(f"  {x['id']} {x['status']} · {x['titulo']}{ca}{' · ' + d if d else ''}")
    j = st["juiz"][-1]["veredito"].upper() if st["juiz"] else ("PENDENTE" if n[ENT] or n[PEND] or n[AND] else "NÃO SE APLICA")
    print(f"  Entregues: {n[ENT]} · Bloqueadas: {n[BLO]} · Pendentes: {n[PEND] + n[AND]} · Juiz: {j}")
    print(f"  LOTE: {'ENCERRADO' if st['encerrado'] else 'ABERTO'}")


def cmd_status(a):
    st = load(False)
    if not st:
        ls = lotes()
        if not ls:
            die("Nenhum lote ainda.")
        st = json.load(open(ls[-1], encoding="utf-8"))
    show(st)


def cmd_goal(a):
    st = load()
    t = a.turnos or 20 * len(st["tasks"]) + 10
    print(f"/goal Conduza o {st['id']} com a skill agents-loop até o fim. Cumprido quando a saída do comando `loop.py close`, executado nesta "
          f"conversa, mostrar \"{st['id']}\", \"Pendentes: 0\" e \"LOTE: ENCERRADO\". Tasks BLOQUEADAS com motivo contam como resolvidas. "
          f"Texto escrito sem a saída real do comando não conta. Restrições: não alterar specs, não fazer merge, não fazer push em {BASE}, "
          f"não encerrar com --forcar. Ou pare após {t} turnos e relate o que falta.")


def cmd_close(a):
    st = load()
    if not a.forcar:
        if any(x["status"] in (PEND, AND) for x in st["tasks"]):
            die("Ainda há tasks pendentes ou em andamento.")
        if precisa_juiz(st):
            die("Falta o veredito do juiz.")
    st["encerrado"], st["fim"] = True, now()
    if a.forcar:
        st["forcado"] = a.forcar
    save(st)
    show(st)
    if a.forcar:
        print(f"  Encerrado à força: {a.forcar}")
    prs = [(x["id"], r, u) for x in st["tasks"] if x["status"] == ENT for r, u in x["prs"].items()]
    if prs:
        print("  Ordem de merge (de baixo para cima):")
        for i, (t, r, u) in enumerate(prs, 1):
            print(f"    {i}. {t} [{r}] {u}")


def cmd_merged(a):
    t = tid(a.task)
    for p in reversed(lotes()):
        st = json.load(open(p, encoding="utf-8"))
        for x in st["tasks"]:
            if x["id"] == t and x["status"] == ENT:
                for u in x["prs"].values():
                    g = subprocess.run(["gh", "pr", "view", u, "--json", "state", "--jq", ".state"], capture_output=True, text=True)
                    if g.stdout.strip() != "MERGED":
                        die(f"{t}: o PR {u} não está MERGED ({g.stdout.strip() or g.stderr.strip() or 'sem resposta'}).")
                x["mergeada"] = True
                save(st)
                print(f"{t}: mergeada ({st['id']}).")
                return
    die(f"{t} não consta como entregue em nenhum lote.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("new"); p.add_argument("nome")
    p = s.add_parser("check"); p.add_argument("ids", nargs="*")
    p = s.add_parser("init"); p.add_argument("ids", nargs="+"); p.add_argument("--ok", action="append", default=[])
    s.add_parser("base")
    s.add_parser("next")
    for c in ("open", "gate"):
        p = s.add_parser(c); p.add_argument("task")
    p = s.add_parser("qa"); p.add_argument("task"); p.add_argument("veredito", choices=["aprovado"]); p.add_argument("--ca"); p.add_argument("--humano", nargs="*")
    for c in ("reject", "block"):
        p = s.add_parser(c); p.add_argument("task"); p.add_argument("motivo")
    p = s.add_parser("deliver"); p.add_argument("task"); p.add_argument("--pr", action="append", default=[])
    p = s.add_parser("judge"); p.add_argument("veredito", choices=["aprovado", "reprovado"]); p.add_argument("resumo")
    s.add_parser("status")
    p = s.add_parser("goal"); p.add_argument("--turnos", type=int)
    p = s.add_parser("close"); p.add_argument("--forcar")
    p = s.add_parser("merged"); p.add_argument("task")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
