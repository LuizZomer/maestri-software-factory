#!/usr/bin/env python3
"""Controle do lote do /agents-loop: fila, dependências, verificação e estado. Não chama agentes: só decide e confere.

Rode de dentro do workspace (acha software-factory/factory.conf subindo as pastas):
  loop.py new "Nome da task"                  cria <TASKS_DIR>/NNN - Nome da task/ com a estrutura padrão
                                              --parte 003: cria a continuação da 003, como 003-2
  loop.py estrutura [001 ...] [--corrigir]    mostra a etapa de cada task e acusa o que foge do padrão;
                                              --corrigir cria o que falta, sem tocar no que existe
  loop.py check [001 002 ...]                 confere se as tasks estão prontas para o loop
  loop.py fila                                lê a lista do README de TASKS_DIR e diz o próximo lote
  loop.py base                                roda a verificação de cada projeto na branch base, antes do lote
  loop.py init 001 002 ... [--ok 000]         abre o lote (--ok: dependência de fora do lote já mergeada)
  loop.py cancelar                            desfaz a abertura do lote, só se nenhuma task começou
  loop.py next                                devolve a próxima task (ou a que está em andamento)
  loop.py open TASK-001                       cria o fichário da task no Maestri e conecta os agentes
  loop.py gate TASK-001                       confere a task inteira, depois de todas as microtasks
  loop.py review TASK-001 aprovado            revisão de código, antes do QA
  loop.py review TASK-001 reprovado "motivo"  conta a rodada de revisão
  loop.py ajuste TASK-001 crivo|vigia "<o que mudou>"   correção pequena de quem revisa ou testa; mantém a revisão válida
  loop.py qa TASK-001 aprovado --ca 5/7 [--humano CA-05] [--pr CA-07]
  loop.py reject TASK-001 "motivo"            QA reprovou a task: conta o ciclo
  loop.py block TASK-001 "motivo"             bloqueia a task e as que dependem dela
  loop.py deliver TASK-001 --pr repo=URL [--pr outro=URL]
                                              só aceita PR aberto, no commit validado e com o CI verde
                 [--sem-ci "<motivo>"]        só com ordem do humano: dispensa CI parado ou ausente, nunca reprovado
  loop.py ci TASK-001                         o CI dispensado terminou: confere e retira o NÃO PROVADO
  loop.py judge aprovado|reprovado "resumo"   veredito do conjunto
  loop.py status | goal [--turnos N]
  loop.py close [--forcar "motivo"]           encerra o lote
  loop.py merged TASK-001                     confere os PRs no GitHub e marca a task como mergeada

REPOS e BASE_BRANCH vêm do factory.conf; o resto, de software-factory/loop/loop.conf (TASKS_DIR, LOOP_MAX, LOOP_CICLOS, LOOP_REVISOES, SKILL_PROJETO,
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
SECOES_TK = ["Objetivo", "O que fazer", "Arquivos", "Testes", "Pronto quando"]      # obrigatórias em cada microtask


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
REVISOES = int(C.get("LOOP_REVISOES") or 3)      # reprovações da revisão de código antes de bloquear
AJUSTES = int(C.get("LOOP_AJUSTES") or 3)
AJUSTE_LINHAS = int(C.get("LOOP_AJUSTE_LINHAS") or 20)
AJUSTE_ARQUIVOS = 3
TESTES = (C.get("TESTES") or "**/test/** **/tests/** **/__tests__/** **/*.spec.* **/*-spec.* **/*.test.* **/*_test.*").split()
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


def numero(n, parte=None):
    """TASK-003 ou, na continuação de uma task dividida, TASK-003-2."""
    return f"TASK-{int(n):03d}" + (f"-{int(parte)}" if parte else "")


def tid(x):
    m = re.fullmatch(r"(?:TASK-)?0*(\d+)(?:-0*(\d+))?", x.strip(), re.I)
    if m:
        return numero(m.group(1), m.group(2))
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
    """{TASK-NNN: (pasta, nome)} a partir de 'NNN - nome' ou 'NNN-P - nome' (aceita 'task-1 - nome')."""
    out = {}
    if not os.path.isdir(TASKS):
        return out
    for d in sorted(os.listdir(TASKS)):
        m = re.match(r"^(?:task[-_ ]?)?0*(\d+)(?:-(\d+))?\s*[-–—]\s*(.+)$", d, re.I)
        if m and os.path.isdir(os.path.join(TASKS, d)):
            t = numero(m.group(1), m.group(2))
            if t in out:
                die(f"Duas pastas com o mesmo número ({t}): '{os.path.basename(out[t][0])}' e '{d}'.")
            out[t] = (os.path.join(TASKS, d), m.group(3).strip())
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


def consultar_pr(url):
    """Estado do PR no GitHub: {state, headRefOid, statusCheckRollup}."""
    try:
        r = subprocess.run(["gh", "pr", "view", url, "--json", "state,headRefOid,statusCheckRollup"], capture_output=True, text=True)
    except FileNotFoundError:
        die("Comando `gh` não encontrado: não dá para conferir o PR.")
    if r.returncode:
        die(f"Não consegui consultar o PR {url}: {r.stderr.strip() or 'sem resposta'}")
    return json.loads(r.stdout)


def resumir_checks(rollup):
    """{verde|ignorado|pendente|vermelho: [nomes]}. Check repetido no mesmo commit: vale a execução mais recente."""
    ultimos = {}
    for c in sorted(rollup or [], key=lambda c: c.get("startedAt") or ""):
        ultimos[(c.get("workflowName"), c.get("name") or c.get("context"))] = c
    out = {"verde": [], "ignorado": [], "pendente": [], "vermelho": []}
    for (_, nome), c in ultimos.items():
        s = c.get("conclusion") or c.get("state") or "PENDING"
        tipo = {"SUCCESS": "verde", "NEUTRAL": "ignorado", "SKIPPED": "ignorado", "PENDING": "pendente", "EXPECTED": "pendente"}.get(s, "vermelho")
        out[tipo].append(nome)
    return out


def visible(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def sem_progresso(text):
    """tasks.md com todas as caixas vazias: marcar o progresso não muda a especificação."""
    return re.sub(r"^(\s*-\s*)\[[xX]\](\s*TK-\d+)", r"\1[ ]\2", text, flags=re.M)


def conferir_microtasks(folder, refs):
    """Uma microtask escrita por TK, completa o bastante para dispensar a techspec. Devolve (arquivos, problemas)."""
    bad, usados = [], []
    todos = sorted(glob.glob(os.path.join(glob.escape(folder), "microtasks", "*.md")))
    for tk, cas in refs.items():
        achados = [p for p in todos if re.match(rf"{tk}(?!\d)", os.path.basename(p))]
        if len(achados) != 1:
            bad.append(f"{tk}: esperava 1 arquivo microtasks/{tk}-<nome>.md e achei {len(achados)}")
            usados += achados
            continue
        p = achados[0]
        usados.append(p)
        nome, s = "microtasks/" + os.path.basename(p), visible(open(p, encoding="utf-8").read())
        if "[PENDENTE]" in s:
            bad.append(f"{nome} tem ponto(s) [PENDENTE]")
        for sec in SECOES_TK:
            m = re.search(rf"^## {sec}[ \t]*\n(.*?)(?=^## |\Z)", s, re.M | re.S)
            if not m or not re.sub(r"[-\s\[\]|]", "", m.group(1)):
                bad.append(f"{nome}: seção '{sec}' ausente ou vazia")
        if re.search(r"(?<!docs/)techspec", s, re.I):
            bad.append(f"{nome} remete à techspec; escreva o conteúdo na própria microtask")
        for ca in cas:
            if not re.search(rf"\b{ca}\b", s):
                bad.append(f"{nome} não cita {ca}, que o tasks.md atribui a {tk}")
    for p in todos:
        if p not in usados:
            bad.append(f"microtasks/{os.path.basename(p)} não está no tasks.md")
    return todos, bad


def spec(t, folder):
    """Lê a pasta e devolve (dados, problemas)."""
    bad, data = [], {}
    files = {"prd": find(folder, "prd.md", "spec.md"), "techspec": find(folder, "techspec.md"),
             "tasks": find(folder, "tasks.md")}
    for k, p in files.items():
        if not p:
            bad.append(f"falta {k}.md")
    if bad:
        return data, bad
    txt = {k: visible(open(p, encoding="utf-8").read()) for k, p in files.items()}
    fm = front(txt["prd"])
    for k in ("prd", "techspec", "tasks"):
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
    cas, humano, no_pr = {}, [], []
    for m in re.finditer(r"^\s*-\s*(?:\[[ xX]\]\s*)?(CA-\d+)\b(.*)$", txt["prd"], re.M):
        if m.group(1) in cas:
            bad.append(f"{m.group(1)} repetido no prd.md")
        cas[m.group(1)] = m.group(2)
        if "[humano]" in m.group(2).lower():
            humano.append(m.group(1))
        if "[pr]" in m.group(2).lower():
            no_pr.append(m.group(1))
            if m.group(1) in humano:
                bad.append(f"{m.group(1)} tem [humano] e [pr]; escolha uma: quem prova é uma pessoa ou o CI")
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
    tks, covered, por_tk = [], set(), {}
    for m in re.finditer(r"^\s*-\s*\[[ xX]\]\s*(TK-\d+)\b(.*)$", txt["tasks"], re.M):
        refs = re.findall(r"CA-\d+", m.group(2))
        if m.group(1) in tks:
            bad.append(f"{m.group(1)} repetida no tasks.md")
        tks.append(m.group(1))
        por_tk[m.group(1)] = refs
        covered |= set(refs)
        for r in refs:
            if r not in cas:
                bad.append(f"{m.group(1)} cita {r}, que não existe no prd.md")
        if "…" in m.group(2):
            bad.append(f"{m.group(1)} ainda está com o texto do modelo")
    if not tks:
        bad.append("tasks.md sem itens '- [ ] TK-01 (CA-01) ...'")
    escritas, probs = conferir_microtasks(folder, por_tk)
    bad += probs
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
    partes = [open(p, encoding="utf-8").read() for k, p in files.items() if k != "tasks"]
    partes += [sem_progresso(open(files["tasks"], encoding="utf-8").read())]
    partes += [os.path.basename(p) + open(p, encoding="utf-8").read() for p in escritas]
    sha = hashlib.sha1("".join(partes).encode()).hexdigest()[:12]
    data = {"deps": [tid(d) for d in as_list(fm.get("depende_de"))], "repos": repos, "cas": sorted(cas), "humano": humano, "pr": no_pr,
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

ITEM = r"^(\s*-\s*\[)([ xX])(\]\s*\**%s\b(?!-\d))"


def fila_do_readme(texto=None):
    """[(TASK-NNN, feita)] na ordem da lista de tasks do README de TASKS_DIR."""
    if texto is None:
        p = os.path.join(TASKS, "README.md")
        texto = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return [(tid(m.group(3)), m.group(1) != " ")
            for m in re.finditer(r"^\s*-\s*\[([ xX])\]\s*(\**)(\d{3}(?:-\d+)?)\b", visible(texto), re.M)]


def feitas_no_readme():
    return {t for t, feita in fila_do_readme() if feita}


def marcar_no_readme(texto, t):
    return re.sub(ITEM % re.escape(t.replace("TASK-", "")), r"\1x\3", texto, count=1, flags=re.M)


def modelo(t, nome, arquivo):
    """Texto do modelo de `arquivo`, já com o número e o nome da task."""
    pasta = os.path.join(SKILL, "templates")
    p = find(os.path.join(pasta, "task"), arquivo) or find(pasta, arquivo)
    s = open(p, encoding="utf-8").read()
    return s.replace("TASK-XXX", t).replace("<título curto>", nome)


def tem_ui(folder):
    p = find(folder, "prd.md")
    return bool(p) and str(front(visible(open(p, encoding="utf-8").read())).get("ui", "")).lower() == "sim"


def obrigatorios(folder):
    """Arquivos que toda pasta tem desde o início, na ordem em que são aprovados."""
    return ["prd.md"] + (["design.md"] if tem_ui(folder) else []) + ["techspec.md", "tasks.md"]


def completar(t, nome, folder):
    """Cria só o que falta e remove microtasks/ vazia. Nunca altera documento existente."""
    criados = []
    for arq in obrigatorios(folder):
        if not os.path.exists(os.path.join(folder, arq)):
            with open(os.path.join(folder, arq), "x", encoding="utf-8") as f:
                f.write(modelo(t, nome, arq))
            criados.append(arq)
    # microtasks/ não é criada aqui: ela nasce com os arquivos, depois que o humano aprova a separação
    mt = os.path.join(folder, "microtasks")
    if os.path.isdir(mt) and set(os.listdir(mt)) <= {".gitkeep"}:
        shutil.rmtree(mt)
        criados.append("(removida a pasta microtasks/ vazia)")
    return criados


def conferir_telas(folder, aprovado):
    """Os prints das telas ficam em screens/. Design antigo, sem o campo `telas`, não precisa deles."""
    sc, p = os.path.join(folder, "screens"), find(folder, "design.md")
    prints = sorted(os.listdir(sc)) if os.path.isdir(sc) else []
    bad = [f"screens/{n}: o nome precisa ser NN-<slug>.png" for n in prints
           if p and not re.fullmatch(r"\d{2}-[a-z0-9]+(-[a-z0-9]+)*\.png", n)]
    if not aprovado:
        return bad
    fm = front(visible(open(p, encoding="utf-8").read()))
    if "telas" in fm and not fm["telas"]:
        bad.append("design.md aprovado sem `telas` (a branch com as telas montadas)")
    if "telas" in fm and not prints:
        bad.append("design.md aprovado sem os prints em screens/")
    return bad


def padrao(folder):
    """Confere a pasta contra o padrão, em qualquer fase. Devolve (etapa, problemas)."""
    bad, nomes, st = [], obrigatorios(folder), {}
    for arq in nomes:
        p = find(folder, arq)
        if not p:
            bad.append(f"falta {arq}")
            continue
        fm = front(visible(open(p, encoding="utf-8").read()))
        st[arq] = fm.get("status", "") or "vazio"
        if st[arq] not in ("rascunho", "aprovado"):
            bad.append(f"{arq}: status '{st[arq]}' (use rascunho ou aprovado)")
        if arq in ("prd.md", "tasks.md") and st[arq] == "aprovado" and not (fm.get("aprovado_por") and fm.get("aprovado_em")):
            bad.append(f"{arq} aprovado sem aprovado_por ou aprovado_em")
    mt = os.path.join(folder, "microtasks")
    bad += conferir_telas(folder, st.get("design.md") == "aprovado")
    for n in sorted(os.listdir(folder)):
        if n not in nomes + ["microtasks"] + (["screens"] if "design.md" in nomes else []):
            extra = " (o prd.md não diz 'ui: sim')" if n == "design.md" else ""
            bad.append(f"{n} não faz parte do padrão{extra}")
    tks = sorted(os.listdir(mt)) if os.path.isdir(mt) else []
    for n in tks:
        if not re.fullmatch(r"TK-\d{2}-[a-z0-9]+(-[a-z0-9]+)*\.md", n):
            bad.append(f"microtasks/{n}: o nome precisa ser TK-NN-<slug>.md")
    aberto = None
    for arq in nomes:
        if st.get(arq) == "aprovado" and aberto:
            bad.append(f"{arq} aprovado antes de {aberto}")
        elif st.get(arq) != "aprovado" and not aberto:
            aberto = arq
    if st.get("tasks.md") == "aprovado":
        txt = visible(open(find(folder, "tasks.md"), encoding="utf-8").read())
        refs = {m.group(1): re.findall(r"CA-\d+", m.group(2))
                for m in re.finditer(r"^\s*-\s*\[[ xX]\]\s*(TK-\d+)\b(.*)$", txt, re.M)}
        bad += conferir_microtasks(folder, refs)[1] if refs else ["tasks.md aprovado sem nenhuma microtask"]
    elif os.path.isdir(mt):
        bad.append("microtasks/ existe antes de a separação ser aprovada no tasks.md")
    etapa = {"prd.md": "1 PRD", "design.md": "2 design", "techspec.md": "3 techspec", "tasks.md": "4 separação e microtasks",
             None: "pronta"}[aberto]
    return etapa, bad


def cmd_estrutura(a):
    fs, ok = folders(), True
    ids = [tid(i) for i in a.ids] or list(fs)
    if not a.ids and os.path.isdir(TASKS):
        conhecidas = {os.path.basename(d) for d, _ in fs.values()}
        for n in sorted(os.listdir(TASKS)):
            if os.path.isdir(os.path.join(TASKS, n)) and n not in conhecidas:
                print(f"FALHA '{n}': o nome da pasta precisa ser 'NNN - nome' ou 'NNN-P - nome'")
                ok = False
    for t in ids:
        if t not in fs:
            print(f"FALHA {t}: não achei a pasta em {TASKS}")
            ok = False
            continue
        folder, nome = fs[t]
        criados = completar(t, nome, folder) if a.corrigir else []
        etapa, bad = padrao(folder)
        print(f"{'FALHA' if bad else 'ok   '} {t} ({nome}): etapa {etapa}")
        if criados:
            print(f"  criado: {', '.join(criados)}")
        for b in bad:
            print(f"  - {b}")
        ok = ok and not bad
    print("ESTRUTURA: OK" if ok else "ESTRUTURA: FORA DO PADRÃO")
    if not ok:
        sys.exit(1)


def cmd_new(a):
    fs = folders()
    if a.parte:
        mae = tid(a.parte)
        if mae not in fs or mae.count("-") > 1:
            die(f"--parte precisa do número de uma task que existe e não é continuação: {a.parte}")
        t = f"{mae}-{max([int(x.split('-')[2]) for x in fs if x.startswith(mae + '-')] or [1]) + 1}"
    else:
        t = numero(max([int(x.split("-")[1]) for x in fs] or [0]) + 1)
    name = re.sub(r'[\\/:*?"<>|]+', " ", a.nome).strip()
    d = os.path.join(TASKS, f"{t[5:]} - {name}")
    os.makedirs(d)
    completar(t, name, d)
    print(f"{t}: {d}")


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
        bad += [b for b in padrao(fs[t][0])[1] if b not in bad]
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


def etapa_que_falta(folder, bad):
    """O que impede a task de entrar no lote, em uma linha."""
    etapa = padrao(folder)[0]
    return bad[0] if etapa == "pronta" else f"etapa {etapa}"


def cmd_fila(a):
    """Lê a lista do README, na ordem, e separa o que já pode entrar no próximo lote."""
    st = load(False)
    if st:
        print(f"LOTE ABERTO: {st['id']}. Siga com `loop.py next`.")
        return
    itens, fs = fila_do_readme(), folders()
    if not itens:
        die(f"{os.path.join(TASKS, 'README.md')} não tem a lista de tasks ('- [ ] **004** Nome').")
    prontas, faltam = [], []
    feitas = feitas_no_readme() | merged_before()
    entregues = {x["id"] for p in lotes() for x in json.load(open(p, encoding="utf-8"))["tasks"] if x["status"] == ENT} - feitas
    for t, _ in itens:
        if t in feitas:
            continue
        if t in entregues:
            faltam.append((t, "entregue, à espera do merge"))
            continue
        if t not in fs:
            faltam.append((t, "não tem pasta"))
            continue
        folder, nome = fs[t]
        data, bad = spec(t, folder)
        bad = bad + [b for b in padrao(folder)[1] if b not in bad]
        presa = [d for d in data.get("deps", []) if d not in feitas and d not in prontas]
        if bad:
            faltam.append((t, f"{nome}: {etapa_que_falta(folder, bad)}"))
        elif presa:
            faltam.append((t, f"{nome}: especificada, espera {', '.join(presa)}"))
        elif len(prontas) < LOTE_MAX:
            prontas.append(t)
        else:
            faltam.append((t, f"{nome}: pronta, fica para o próximo lote"))
    print(f"Feitas: {sum(1 for t, _ in itens if t in feitas)} de {len(itens)}")
    for t, why in faltam[:5]:
        print(f"  depois  {t} ({why})")
    if len(faltam) > 5:
        print(f"  e mais {len(faltam) - 5}")
    if prontas:
        print("PRÓXIMO LOTE: " + " ".join(t.replace("TASK-", "") for t in prontas))
    else:
        print("NADA PRONTO" + (f": especifique a {faltam[0][0].replace('TASK-', '')} primeiro" if faltam else ": a lista acabou"))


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
    fora = merged_before() | feitas_no_readme() | {tid(i) for i in a.ok}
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


def cmd_cancelar(a):
    st = load()
    if any(x["status"] != PEND or heads(x) for x in st["tasks"]):
        die("O lote já começou: conduza até o `loop.py close`.")
    os.remove(os.path.join(LOOP, st["id"] + ".json"))
    print(f"{st['id']} cancelado antes de começar. Nenhuma task foi alterada.")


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
    print(f"  microtasks: {', '.join(x['tks']) or '-'} · ciclo de QA {x['ciclos']}/{CICLOS} · revisões reprovadas {x.get('revisoes', 0)}/{REVISOES}")
    if x.get("review"):
        print("  último commit revisado: " + ", ".join(f"{r}@{h[:8]}" for r, h in x["review"]["heads"].items()))
    if x["motivo"]:
        print(f"  motivo/apontamentos: {x['motivo']}")
    if novo:
        print(f"  abrir: loop.py open {x['id']}")


def nomes_no_canvas(agentes):
    """Nome completo de cada agente no Maestri: 'Forja' vira 'Forja · Software Engineer'. Sem achar um único, fica o curto, e o connect acusa."""
    try:
        lista = subprocess.run(["maestri", "list"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        die("Comando `maestri` não encontrado. Rode no terminal do Orchestrator.")
    nomes = set(re.findall(r'^\s*- name: "([^"]+)", role:', lista, re.M))
    out = []
    for ag in agentes:
        achados = [n for n in nomes if n == ag or n.startswith(ag + " ")]
        out.append(ag if ag in achados or len(achados) != 1 else achados[0])
    return out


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
            pedido = (f"Especificação aprovada em `{x['dir']}/` (prd.md, {'design.md, ' if x.get('ui') else ''}techspec.md, tasks.md e microtasks/). Só leitura, salvo o [x] do tasks.md." if x["dir"]
                      else f"Ajuste de integração pedido pelo juiz do lote:\n\n{x['motivo']}")
            t = t.replace("<texto literal do pedido>", pedido + "\n\nModo loop: as instruções de `software-factory/loop/instrucoes/` "
                          "valem sobre o fluxo normal do papel.")
        decl.append(["maestri", "note", "create", t, "--name", f"{x['id']}-{nome}", "--stack", x["id"], "--color", cor])
    decl += [["maestri", "connect", x["id"], ag] for ag in nomes_no_canvas(AGENTES)]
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
        if not rel.startswith(".."):
            lista = os.path.join(rel, os.path.basename(x["dir"]), "tasks.md") if x["dir"] else ""
            depois = git(repo, "show", f"{h}:{lista}") if lista else ""
            so_progresso = bool(depois) and sem_progresso(depois) == sem_progresso(git(repo, "show", f"{base}:{lista}"))
            mapa = os.path.join(rel, "README.md")
            antes, agora = git(repo, "show", f"{base}:{mapa}"), git(repo, "show", f"{h}:{mapa}")
            marcado = marcar_no_readme(antes, x["id"])
            if [f for f in alterados(repo, base, h, [f":(literal){rel}"])
                    if not (f == lista and so_progresso) and not (f == mapa and x["dir"] and agora == marcado)]:
                bad.append(f"{r}: a branch altera {rel} (no loop, só o [x] do tasks.md da própria task e o da linha dela no README.md podem mudar)")
            elif x["dir"] and agora != marcado:
                bad.append(f"{r}: sem [x] na linha da task em {mapa}")
            faltam = [tk for tk in x["tks"] if lista and not re.search(rf"^\s*-\s*\[[xX]\]\s*{tk}\b", depois, re.M)]
            if faltam:
                bad.append(f"{r}: sem [x] no tasks.md: {', '.join(faltam)}")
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
    if x.get("pronto") != hs:       # `antes` é o commit que estava com quem revisa quando ele fez um ajuste
        x["antes"], x["pronto"] = x.get("pronto") or {}, hs
    save(st)
    print(f"GATE {x['id']}: OK · " + ", ".join(f"{r}@{h[:8]}" for r, h in hs.items()))


def cmd_review(a):
    st = load()
    x = active(st, a.task)
    if not x["gate"] or x["gate"] != heads(x):
        die("A task mudou depois da última verificação (ou ainda não passou). Rode `loop.py gate` antes de registrar a revisão.")
    if a.veredito == "aprovado":
        x["review"] = {"heads": x["gate"], "em": now()}
        save(st)
        print(f"REVISÃO {x['id']}: APROVADA · " + ", ".join(f"{r}@{h[:8]}" for r, h in x["gate"].items()))
        return
    if not a.motivo:
        die("Informe os apontamentos: loop.py review TASK-NNN reprovado \"<resumo>\"", 2)
    x["gate"], x["motivo"], x["revisoes"] = {}, a.motivo, x.get("revisoes", 0) + 1
    if x["revisoes"] > REVISOES:
        block(st, x, f"{REVISOES} correções de revisão esgotadas; último: {a.motivo}")
        save(st)
        sys.exit(3)
    save(st)
    print(f"CORREÇÃO AUTORIZADA: {x['id']} · revisão {x['revisoes']}/{REVISOES}")


def limites_do_ajuste(repo, de, para):
    """Motivos para o ajuste não ser pequeno. Teste não conta no tamanho."""
    if not de or git(repo, "merge-base", de, para) != de:
        return ["não parte do commit que estava em revisão"]
    bad = []
    vigiados = alterados(repo, de, para, [f":(glob){p}" for p in VIGIADOS])
    if vigiados:
        bad.append(f"toca configuração vigiada: {', '.join(vigiados)}")
    todos = git(repo, "diff", "--numstat", "--no-renames", de, para, check=True).splitlines()
    if any(ln.startswith("-\t") for ln in todos):
        bad.append("altera arquivo binário (imagem golden?)")
    producao = git(repo, "diff", "--numstat", "--no-renames", de, para, "--", ".", *[f":(exclude,glob){p}" for p in TESTES], check=True).splitlines()
    linhas = sum(int(n) for ln in producao for n in ln.split("\t")[:2] if n.isdigit())
    if linhas > AJUSTE_LINHAS or len(producao) > AJUSTE_ARQUIVOS:
        bad.append(f"{linhas} linhas em {len(producao)} arquivos de produção (máximo: {AJUSTE_LINHAS} em {AJUSTE_ARQUIVOS})")
    return bad


def cmd_ajuste(a):
    st = load()
    x = active(st, a.task)
    if not x["gate"] or x["gate"] != heads(x):
        die("Rode `loop.py gate` no commit do ajuste antes de registrá-lo.")
    de = x.get("antes", {}) if a.autor == "crivo" else (x.get("review") or {}).get("heads", {})
    mudou = {r: h for r, h in x["gate"].items() if h != de.get(r)}
    if not mudou:
        die("Nada mudou desde o commit que estava em avaliação.")
    if len(x.get("ajustes", [])) >= AJUSTES:
        die(f"A task já teve {AJUSTES} ajustes diretos. Siga o caminho normal.")
    bad = [f"{r}: {m}" for r, h in mudou.items() for m in limites_do_ajuste(REPOS[r], de.get(r), h)]
    if bad:
        die("AJUSTE RECUSADO: " + "; ".join(bad) + ". Siga o caminho normal.")
    x.setdefault("ajustes", []).append({"autor": a.autor, "resumo": a.resumo, "heads": x["gate"], "em": now()})
    x["review"] = {"heads": x["gate"], "em": now()}
    save(st)
    print(f"AJUSTE {x['id']}: ACEITO · {a.autor} · {len(x['ajustes'])}/{AJUSTES} · " + ", ".join(f"{r}@{h[:8]}" for r, h in mudou.items()))


def cmd_qa(a):
    st = load()
    x = active(st, a.task)
    if not x["gate"] or x["gate"] != heads(x):
        die("A task mudou depois da última verificação (ou ainda não passou). Rode `loop.py gate` antes de registrar o QA.")
    if (x.get("review") or {}).get("heads") != x["gate"]:
        die("Falta a revisão de código deste commit. Registre com `loop.py review` antes do QA.")
    m = re.fullmatch(r"(\d+)/(\d+)", a.ca or "")
    humano = sorted(set(re.findall(r"CA-\d+", " ".join(a.humano or []))))
    no_pr = sorted(set(re.findall(r"CA-\d+", " ".join(a.pr or []))))
    if x["dir"]:
        if no_pr != sorted(x.get("pr", [])):
            die(f"--pr precisa citar exatamente os CAs marcados [pr] no prd.md: {', '.join(sorted(x.get('pr', []))) or 'nenhum'}.")
        extra = [c for c in humano if c not in x["humano"]]
        if extra:
            die(f"{', '.join(extra)} não está marcado [humano] no prd.md: precisa ser testado pelo Vigia ou a task é bloqueada.")
        if not m or int(m.group(2)) != len(x["cas"]) or int(m.group(1)) + len(humano) + len(no_pr) != len(x["cas"]):
            die(f"A conta não fecha: o PRD tem {len(x['cas'])} CAs. Informe --ca <atendidos>/{len(x['cas'])} e, se houver, --humano e --pr com os que faltam.")
    x["qa"] = {"heads": x["gate"], "ca": a.ca or "-", "humano": humano, "pr": no_pr, "em": now()}
    save(st)
    print(f"QA {x['id']}: APROVADO · {a.ca or '-'} CAs" + (f" · para o humano: {', '.join(humano)}" if humano else "")
          + (f" · a provar no CI do PR: {', '.join(no_pr)}" if no_pr else ""))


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


def conferir_prs(x, prs, h, sem_ci):
    """Recusa a entrega sem PR aberto no commit validado e com o CI verde. Devolve os checks aprovados."""
    verdes, pendentes, vermelhos = [], [], []
    for r, url in prs.items():
        p = consultar_pr(url)
        if p["state"] != "OPEN":
            die(f"{r}: o PR {url} está {p['state']}, não aberto.")
        if p["headRefOid"] != h[r]:
            die(f"{r}: o PR {url} está no commit {p['headRefOid'][:8]}, e o validado é {h[r][:8]}.")
        c = resumir_checks(p["statusCheckRollup"])
        verdes += c["verde"]
        pendentes += c["pendente"]
        vermelhos += c["vermelho"]
    if vermelhos:
        die(f"CI REPROVADO: {', '.join(vermelhos)}. Defeito da task: `loop.py reject {x['id']} \"CI: <resumo>\"` e devolva à Forja.")
    if sem_ci:
        return verdes
    if pendentes:
        die(f"CI EM ANDAMENTO: {', '.join(pendentes)}. Espere terminar e rode o deliver de novo.")
    if x.get("pr") and not verdes:
        die(f"Nenhum check aprovado no PR, e {', '.join(x['pr'])} depende do CI. Confira se o workflow disparou.")
    return verdes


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
    verdes = conferir_prs(x, {r: prs[r] for r in h}, h, a.sem_ci)
    x["sem_ci"] = a.sem_ci or ""
    x["prs"], x["status"], x["motivo"], x["fim"] = {r: prs[r] for r in h}, ENT, "", now()
    save(st)
    print(f"ENTREGUE: {x['id']} · " + " ".join(x["prs"].values()) + (f" · CI verde: {', '.join(verdes)}" if verdes else " · sem CI neste PR") + aviso_sem_ci(x))


def cmd_ci(a):
    """O CI dispensado na entrega terminou: confere no GitHub e retira a dispensa."""
    st = load()
    x = get(st, a.task)
    if x["status"] != ENT or not x.get("sem_ci"):
        die(f"{x['id']} não foi entregue com o CI dispensado.")
    verdes = []
    for r, url in x["prs"].items():
        p = consultar_pr(url)
        if p["headRefOid"] != x["qa"]["heads"][r]:
            die(f"{r}: o PR {url} não está no commit validado.")
        c = resumir_checks(p["statusCheckRollup"])
        if c["vermelho"] or c["pendente"]:
            die(f"{r}: CI ainda não está verde: {', '.join(c['vermelho'] + c['pendente'])}.")
        verdes += c["verde"]
    if not verdes:
        die("Nenhum check aprovado no PR.")
    x["sem_ci"] = ""
    save(st)
    print(f"CI {x['id']}: VERDE · {', '.join(verdes)}" + (f" · provados: {', '.join(x['pr'])}" if x.get("pr") else ""))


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


def aviso_sem_ci(x):
    if not x.get("sem_ci"):
        return ""
    return f" · CI DISPENSADO ({x['sem_ci']})" + (f", NÃO PROVADO: {', '.join(x['pr'])}" if x.get("pr") else "")


def show(st):
    n = {s: sum(1 for x in st["tasks"] if x["status"] == s) for s in (ENT, BLO, PEND, AND)}
    print(f"STATUS DO LOOP · {st['id']} · {now()}")
    for x in st["tasks"]:
        d = " ".join(x["prs"].values()) if x["status"] == ENT else x["motivo"]
        ca = f" · QA {x['qa']['ca']}" + (f" (humano: {', '.join(x['qa']['humano'])})" if x["qa"]["humano"] else "") if x["qa"] else ""
        print(f"  {x['id']} {x['status']} · {x['titulo']}{ca}{' · ' + d if d else ''}{aviso_sem_ci(x)}")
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
    """Curto de propósito: as restrições e o modo de conduzir estão na skill."""
    st = load()
    ids = " ".join(x["id"].removeprefix("TASK-") for x in st["tasks"])
    limite = f", ou {a.turnos} turnos" if a.turnos else ""
    print(f'/goal agents-loop {ids}: até a saída do loop.py close mostrar "LOTE: ENCERRADO"{limite}')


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
    p = s.add_parser("new"); p.add_argument("nome"); p.add_argument("--parte")
    p = s.add_parser("check"); p.add_argument("ids", nargs="*")
    p = s.add_parser("init"); p.add_argument("ids", nargs="+"); p.add_argument("--ok", action="append", default=[])
    p = s.add_parser("estrutura"); p.add_argument("ids", nargs="*"); p.add_argument("--corrigir", action="store_true")
    s.add_parser("fila")
    s.add_parser("base")
    s.add_parser("next")
    s.add_parser("cancelar")
    for c in ("open", "gate", "ci"):
        p = s.add_parser(c); p.add_argument("task")
    p = s.add_parser("qa"); p.add_argument("task"); p.add_argument("veredito", choices=["aprovado"]); p.add_argument("--ca"); p.add_argument("--humano", nargs="*"); p.add_argument("--pr", nargs="*")
    p = s.add_parser("review"); p.add_argument("task"); p.add_argument("veredito", choices=["aprovado", "reprovado"]); p.add_argument("motivo", nargs="?")
    p = s.add_parser("ajuste"); p.add_argument("task"); p.add_argument("autor", choices=["crivo", "vigia"]); p.add_argument("resumo")
    for c in ("reject", "block"):
        p = s.add_parser(c); p.add_argument("task"); p.add_argument("motivo")
    p = s.add_parser("deliver"); p.add_argument("task"); p.add_argument("--pr", action="append", default=[]); p.add_argument("--sem-ci")
    p = s.add_parser("judge"); p.add_argument("veredito", choices=["aprovado", "reprovado"]); p.add_argument("resumo")
    s.add_parser("status")
    p = s.add_parser("goal"); p.add_argument("--turnos", type=int)
    p = s.add_parser("close"); p.add_argument("--forcar")
    p = s.add_parser("merged"); p.add_argument("task")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
