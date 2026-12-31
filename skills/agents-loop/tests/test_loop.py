"""Testes do loop.py em repositórios descartáveis. Rodar: python3 -m unittest discover -s skills/agents-loop/tests"""
import json, os, shutil, subprocess, sys, tempfile, unittest

LOOP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "loop.py")
VERIFY = "app/.agents/skills/qc/verify.sh"
MICRO = "# TK-01 — algo\n" + "".join(f"## {s}\nCA-01 faz algo\n" for s in ("Objetivo", "O que fazer", "Arquivos", "Testes", "Pronto quando"))
TASKS = "docs/tasks/001 - Um/tasks.md"
FEITA = f"sed -i 's/- \\[ \\] TK/- [x] TK/' '{TASKS}'"


APROVADO = "status: aprovado\naprovado_por: Humano\naprovado_em: 2026-01-01"


class Base(unittest.TestCase):
    ui, link = "não", True

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.ws = os.path.join(self.tmp, "ws")
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "PATH": self.tmp + "/bin:" + os.environ["PATH"]}
        self.sh(f"git init -q --bare -b main {self.tmp}/o.git; git init -q -b main {self.ws}", self.tmp)
        self.sh(f"git remote add origin {self.tmp}/o.git; echo software-factory/ > .git/info/exclude")
        self.write("app/codigo", "bom")
        self.write("app/package.json", "{}")
        self.write("eslint.config.mjs", "rigor")
        self.write(VERIFY, "grep -q bom app/codigo")
        pasta = ".agents/skills" if self.link else ".claude/skills"
        self.write(f"{pasta}/projeto/scripts/verificar.sh", f"bash {VERIFY}")
        if self.link:
            self.sh("mkdir -p .claude && ln -s ../.agents/skills .claude/skills")
        self.write("software-factory/factory.conf", f'REPOS="{self.ws}"\nBASE_BRANCH="main"\n')
        self.write("software-factory/loop/loop.conf", 'PROTEGIDOS="**/eslint.config.*"\nVIGIADOS="**/package.json"\n')
        self.spec()
        self.sh("git add -A; git commit -qm base; git push -q -u origin main")

    def spec(self, **extra):
        d = "docs/tasks/001 - Um/"
        self.write(d + "prd.md", f"---\n{APROVADO}\nui: {self.ui}\n---\n- [ ] CA-01 — faz algo\n")
        self.write(d + "techspec.md", "---\nstatus: aprovado\n---\n")
        self.write(d + "tasks.md", f"---\n{APROVADO}\n---\n- [ ] TK-01 (CA-01) algo\n")
        self.write(d + "microtasks/TK-01-algo.md", MICRO)
        for k, v in extra.items():
            self.write(d + k + ".md", v)

    def write(self, path, text, root=None):
        p = os.path.join(root or self.ws, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text + "\n")

    def sh(self, cmd, cwd=None):
        r = subprocess.run(["bash", "-ec", cmd], cwd=cwd or self.ws, env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def loop(self, *args):
        r = subprocess.run([sys.executable, LOOP, *args], cwd=self.ws, env=self.env, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr


class Gate(Base):
    def gate(self, cmd, feita=True):
        for c in (("base",), ("init", "001"), ("next",)):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)
        wt = self.tmp + "/wt"
        self.sh(f"git worktree add -q {wt} -b feat/TASK-001-um origin/main")
        self.sh(f"{cmd}; {FEITA if feita else 'true'}; git add -A; git commit -qm 'TASK-001 TK-01: x'", wt)
        return self.loop("gate", "001")

    def reprova(self, cmd, arquivo):
        rc, out = self.gate(cmd)
        self.assertEqual(rc, 1, out)
        self.assertIn("altera regras do loop", out)
        self.assertIn(arquivo, out)
        self.assertNotIn("verificação ws: OK", out)

    def test_mudanca_normal_passa(self):
        rc, out = self.gate("echo mais >> app/codigo")
        self.assertEqual(rc, 0, out)

    def test_codigo_quebrado_reprova(self):
        rc, out = self.gate("echo ruim > app/codigo")
        self.assertEqual(rc, 1, out)

    def test_skill_do_projeto_atras_de_link(self):
        self.reprova("echo 'exit 0' > .agents/skills/projeto/scripts/verificar.sh", ".agents/skills/projeto")

    def test_script_chamado_pela_skill(self):
        self.reprova(f"echo ruim > app/codigo; echo 'exit 0' > {VERIFY}", VERIFY)

    def test_troca_do_link_por_pasta(self):
        self.reprova("rm .claude/skills; mkdir -p .claude/skills/projeto/scripts; echo 'exit 0' > .claude/skills/projeto/scripts/verificar.sh",
                     ".claude/skills")

    def test_mover_a_regra_conta_como_mudanca(self):
        self.reprova(f"git mv {VERIFY} app/outro.sh", VERIFY)

    def test_rules_e_agents_md(self):
        self.reprova("echo x > AGENTS.md", "AGENTS.md")

    def test_protegidos_da_configuracao(self):
        self.reprova("echo frouxo > eslint.config.mjs", "eslint.config.mjs")

    def test_vigiado_avisa_sem_reprovar(self):
        rc, out = self.gate("echo '{\"a\":1}' > app/package.json")
        self.assertEqual(rc, 0, out)
        self.assertIn("ATENÇÃO ws: app/package.json", out)


    def test_microtask_sem_marcar_reprova(self):
        rc, out = self.gate("echo mais >> app/codigo", feita=False)
        self.assertEqual(rc, 1, out)
        self.assertIn("sem [x] no tasks.md: TK-01", out)

    def test_outra_mudanca_na_spec_reprova(self):
        for i, cmd in enumerate((f"echo '- [ ] TK-02 (CA-01) extra' >> '{TASKS}'", "echo x >> 'docs/tasks/001 - Um/microtasks/TK-01-algo.md'",
                                 "echo x >> 'docs/tasks/001 - Um/prd.md'")):
            with self.subTest(cmd):
                if i:
                    self.tearDown(); self.doCleanups(); self.setUp()
                rc, out = self.gate(cmd)
                self.assertEqual(rc, 1, out)
                self.assertIn("só o [x] do tasks.md", out)


class Continuacao(Base):
    def test_new_parte_cria_ao_lado_da_original(self):
        self.assertEqual(self.loop("new", "Um no app", "--parte", "1")[0], 0)
        self.assertTrue(os.path.isdir(self.ws + "/docs/tasks/001-2 - Um no app"))
        self.assertIn("TASK-001-3", self.loop("new", "Mais", "--parte", "001")[1])
        self.assertIn("TASK-002:", self.loop("new", "Dois")[1])
        self.assertEqual(self.loop("new", "x", "--parte", "001-2")[0], 1)
        self.assertEqual(self.loop("new", "x", "--parte", "009")[0], 1)
        rc, out = self.loop("estrutura")
        self.assertEqual(rc, 0, out)
        self.assertIn("TASK-001-2 (Um no app)", out)

    def test_dependencia_e_branch_da_continuacao(self):
        self.sh("cp -r 'docs/tasks/001 - Um' 'docs/tasks/001-2 - Dois'; "
                "sed -i 's/^ui:/depende_de: [001]\\nui:/' 'docs/tasks/001-2 - Dois/prd.md'; git add -A; git commit -qm x; git push -q")
        self.assertEqual(self.loop("base")[0], 0)
        rc, out = self.loop("init", "001-2", "001")
        self.assertEqual(rc, 0, out)
        self.assertIn("TASK-001 -> TASK-001-2", out)

    def test_goal_e_so_a_skill_as_tasks_e_o_fim(self):
        for c in (("base",), ("init", "001")):
            self.assertEqual(self.loop(*c)[0], 0)
        self.assertEqual(self.loop("goal")[1].strip(), '/goal agents-loop 001: até a saída do loop.py close mostrar "LOTE: ENCERRADO"')
        self.assertIn(", ou 40 turnos", self.loop("goal", "--turnos", "40")[1])

    def test_open_conecta_pelo_nome_completo(self):
        self.write("lista", '  - name: "Forja · Software Engineer", role: "R"\n    ⎿ agent: "Vigia · Outro"\n  - name: "Vigia", role: "R"\n'
                            '  - name: "Vigia · QA Engineer", role: "R"\n  - name: "Farol · A", role: "R"\n  - name: "Farol · B", role: "R"', self.tmp)
        self.write("bin/maestri", f'#!/bin/sh\n[ "$1" = list ] && cat {self.tmp}/lista\n[ "$1" = connect ] && echo "$3" >> {self.tmp}/conectados\nexit 0', self.tmp)
        self.sh(f"chmod +x {self.tmp}/bin/maestri; mkdir -p software-factory/templates")
        modelos = os.path.join(os.path.dirname(LOOP), "..", "..", "..", "template", "templates")
        self.sh(f"cp '{modelos}'/*.md software-factory/templates/")
        for c in (("base",), ("init", "001"), ("next",), ("open", "001")):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.sh(f"cat {self.tmp}/conectados").splitlines(), ["Forja · Software Engineer", "Vigia", "Farol"])

    def test_cancelar_so_antes_de_comecar(self):
        for c in (("base",), ("init", "001"), ("cancelar",), ("init", "001"), ("next",)):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.loop("cancelar")[0], 1)


class CriterioUnico(unittest.TestCase):
    """Forja e Crivo leem o mesmo critério, e ele não se repete em outro lugar."""
    def ler(self, nome):
        with open(os.path.join(os.path.dirname(LOOP), "..", "instrucoes", nome), encoding="utf-8") as f:
            return f.read()

    def test_os_dois_apontam_para_o_mesmo_arquivo(self):
        for nome in ("forja.md", "revisor.md"):
            self.assertIn("software-factory/loop/instrucoes/codigo.md", self.ler(nome))

    def test_a_lista_so_existe_no_codigo_md(self):
        for item in ("**Arquitetura**", "**Duplicação**", "| Importante |"):
            self.assertIn(item, self.ler("codigo.md"))
            for nome in ("forja.md", "revisor.md", "vigia.md"):
                self.assertNotIn(item, self.ler(nome))


class Revisao(Gate):
    def test_qa_exige_revisao_do_commit_atual(self):
        self.assertEqual(self.gate("echo mais >> app/codigo")[0], 0)
        rc, out = self.loop("qa", "001", "aprovado", "--ca", "1/1")
        self.assertEqual(rc, 1, out)
        self.assertIn("Falta a revisão de código", out)
        self.assertEqual(self.loop("review", "001", "aprovado")[0], 0)
        rc, out = self.loop("qa", "001", "aprovado", "--ca", "1/1")
        self.assertEqual(rc, 0, out)

    def test_correcao_depois_da_revisao_exige_revisar_de_novo(self):
        self.gate("echo mais >> app/codigo")
        self.loop("review", "001", "aprovado")
        self.assertEqual(self.loop("reject", "001", "defeito")[0], 0)
        self.sh("echo conserto >> app/codigo; git add -A; git commit -qm 'TASK-001 TK-01: conserto'", cwd=self.arvore())
        self.assertEqual(self.loop("gate", "001")[0], 0)
        self.assertIn("Falta a revisão de código", self.loop("qa", "001", "aprovado", "--ca", "1/1")[1])

    def test_revisao_sem_gate_e_recusada(self):
        for c in (("base",), ("init", "001"), ("next",)):
            self.loop(*c)
        self.assertEqual(self.loop("review", "001", "aprovado")[0], 1)

    def test_reprovar_conta_e_bloqueia_no_limite(self):
        self.gate("echo mais >> app/codigo")
        self.assertEqual(self.loop("review", "001", "reprovado")[0], 2)
        for n in (1, 2, 3):
            rc, out = self.loop("review", "001", "reprovado", "duplicado")
            self.assertEqual(rc, 0, out)
            self.assertIn(f"revisão {n}/3", out)
            self.assertEqual(self.loop("gate", "001")[0], 0)
        rc, out = self.loop("review", "001", "reprovado", "duplicado")
        self.assertEqual(rc, 3, out)
        self.assertIn("BLOQUEADA", out)

    def arvore(self):
        for ln in self.sh("git worktree list --porcelain; git branch --show-current").splitlines():
            if ln.startswith("worktree "):
                cur = ln[9:]
            elif ln.startswith("branch refs/heads/feat/TASK-001"):
                return cur
        return self.ws


class AjusteDireto(Base):
    """Crivo e Vigia corrigem o que é pequeno sem nova volta; o script confere o tamanho."""
    def setUp(self):
        super().setUp()
        self.wt = self.tmp + "/wt"
        rc, out = Gate.gate(self, "true")
        self.assertEqual(rc, 0, out)

    def commita(self, cmd):
        self.sh(f"{cmd}; git add -A; git commit -qm 'fix: ajuste (TASK-001 TK-01)'", self.wt)

    def muda(self, cmd):
        self.commita(cmd)
        rc, out = self.loop("gate", "001")
        self.assertEqual(rc, 0, out)

    def test_crivo_ajusta_e_a_revisao_fica_registrada(self):
        self.muda("echo ajuste >> app/codigo")
        rc, out = self.loop("ajuste", "001", "crivo", "nome errado")
        self.assertEqual(rc, 0, out)
        self.assertIn("ACEITO · crivo · 1/3", out)
        self.assertEqual(self.loop("qa", "001", "aprovado", "--ca", "1/1")[0], 0)

    def test_vigia_ajusta_sem_nova_revisao_mas_exige_gate(self):
        self.assertEqual(self.loop("review", "001", "aprovado")[0], 0)
        self.commita("echo ajuste >> app/codigo")
        self.assertIn("Rode `loop.py gate`", self.loop("ajuste", "001", "vigia", "cor")[1])
        self.assertEqual(self.loop("gate", "001")[0], 0)
        self.assertEqual(self.loop("qa", "001", "aprovado", "--ca", "1/1")[0], 1)
        self.assertEqual(self.loop("ajuste", "001", "vigia", "cor")[0], 0)
        self.assertEqual(self.loop("qa", "001", "aprovado", "--ca", "1/1")[0], 0)

    def test_vigia_nao_ajusta_sem_revisao_previa(self):
        self.muda("echo ajuste >> app/codigo")
        self.assertIn("não parte do commit", self.loop("ajuste", "001", "vigia", "x")[1])

    def test_grande_demais_e_recusado_e_teste_nao_conta(self):
        self.muda("mkdir -p app/test && seq 200 > app/test/novo && seq 20 > app/ok")
        self.assertEqual(self.loop("ajuste", "001", "crivo", "x")[0], 0)
        self.muda("seq 21 > app/grande")
        rc, out = self.loop("ajuste", "001", "crivo", "x")
        self.assertEqual(rc, 1, out)
        self.assertIn("21 linhas", out)

    def test_muitos_arquivos_binario_e_sem_mudanca(self):
        self.assertIn("Nada mudou", self.loop("review", "001", "aprovado")[1] + self.loop("ajuste", "001", "vigia", "x")[1])
        self.muda("for i in 1 2 3 4; do echo a > app/a$i; done")
        self.assertIn("4 arquivos", self.loop("ajuste", "001", "vigia", "x")[1])
        self.muda("rm app/a*; mkdir -p app/test; printf 'a\\000b' > app/test/golden.png")
        self.assertIn("binário", self.loop("ajuste", "001", "vigia", "x")[1])

    def test_limite_de_ajustes_por_task(self):
        for i in range(3):
            self.muda(f"echo {i} >> app/codigo")
            self.assertEqual(self.loop("ajuste", "001", "crivo", "x")[0], 0)
        self.muda("echo fim >> app/codigo")
        self.assertIn("já teve 3 ajustes", self.loop("ajuste", "001", "crivo", "x")[1])


class CriterioDoPr(Gate):
    """CA [pr]: fica fora do QA e só o CI verde do PR libera a entrega."""
    URL = "https://github.com/x/y/pull/1"

    def setUp(self):
        super().setUp()
        d = "docs/tasks/001 - Um/"
        self.write(d + "prd.md", f"---\n{APROVADO}\nui: não\n---\n- [ ] CA-01 — faz algo\n- [ ] CA-02 [pr] — CI verde\n")
        self.write(d + "tasks.md", f"---\n{APROVADO}\n---\n- [ ] TK-01 (CA-01, CA-02) algo\n")
        self.write(d + "microtasks/TK-01-algo.md", MICRO + "CA-02")
        self.sh("git add -A; git commit -qm pr; git push -q")

    def pronta(self):
        rc, out = self.gate("echo mais >> app/codigo")
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.loop("review", "001", "aprovado")[0], 0)
        rc, out = self.loop("qa", "001", "aprovado", "--ca", "1/2", "--pr", "CA-02")
        self.assertEqual(rc, 0, out)
        self.assertIn("a provar no CI do PR: CA-02", out)
        self.sh("git push -q origin feat/TASK-001-um")
        self.commit = self.sh("git rev-parse feat/TASK-001-um").strip()

    def entrega(self, checks, estado="OPEN", commit=None):
        self.write("pr.json", json.dumps({"state": estado, "headRefOid": commit or self.commit, "statusCheckRollup": checks}), self.tmp)
        self.write("bin/gh", f"#!/bin/sh\ncat {self.tmp}/pr.json", self.tmp)
        self.sh(f"chmod +x {self.tmp}/bin/gh")
        return self.loop("deliver", "001", "--pr", f"ws={self.URL}")

    def check(self, conclusao, nome="verify", inicio="2026-01-01T00:00:00Z"):
        return {"__typename": "CheckRun", "name": nome, "workflowName": "ci", "conclusion": conclusao, "startedAt": inicio,
                "status": "COMPLETED" if conclusao else "IN_PROGRESS"}

    def test_marcas_juntas_reprovam(self):
        self.write("docs/tasks/001 - Um/prd.md", f"---\n{APROVADO}\nui: não\n---\n- [ ] CA-01 — a\n- [ ] CA-02 [pr] [humano] — b\n")
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 1, out)
        self.assertIn("CA-02 tem [humano] e [pr]", out)

    def test_qa_exige_citar_os_marcados(self):
        self.gate("echo mais >> app/codigo")
        self.loop("review", "001", "aprovado")
        for args in (("--ca", "2/2"), ("--ca", "0/2", "--pr", "CA-01", "CA-02"), ("--ca", "2/2", "--pr", "CA-02")):
            with self.subTest(args):
                self.assertEqual(self.loop("qa", "001", "aprovado", *args)[0], 1)

    def test_entrega_so_com_ci_verde(self):
        self.pronta()
        for checks, msg in (([], "Nenhum check aprovado"), ([self.check("SKIPPED")], "Nenhum check aprovado"),
                            ([self.check("SUCCESS"), self.check("", "apk")], "CI EM ANDAMENTO: apk"),
                            ([self.check("SUCCESS"), self.check("FAILURE", "apk")], "CI REPROVADO: apk"),
                            ([{"context": "externo", "state": "ERROR"}], "CI REPROVADO: externo")):
            with self.subTest(msg):
                rc, out = self.entrega(checks)
                self.assertEqual(rc, 1, out)
                self.assertIn(msg, out)
        rc, out = self.entrega([self.check("SUCCESS"), self.check("SKIPPED", "opcional")])
        self.assertEqual(rc, 0, out)
        self.assertIn("CI verde: verify", out)

    def test_sem_ci_dispensa_parado_mas_nunca_vermelho(self):
        self.pronta()
        self.entrega([self.check("FAILURE")])
        cmd = ("deliver", "001", "--pr", f"ws={self.URL}", "--sem-ci", "fila parada")
        self.assertIn("CI REPROVADO", self.loop(*cmd)[1])
        self.assertEqual(self.entrega([self.check("")])[0], 1)
        rc, out = self.loop(*cmd)
        self.assertEqual(rc, 0, out)
        self.assertIn("CI DISPENSADO (fila parada), NÃO PROVADO: CA-02", out)
        self.assertIn("NÃO PROVADO: CA-02", self.loop("status")[1])
        self.assertIn("ainda não está verde", self.loop("ci", "001")[1])
        self.entrega([self.check("SUCCESS")], estado="MERGED")
        self.assertIn("VERDE · verify · provados: CA-02", self.loop("ci", "001")[1])
        self.assertNotIn("NÃO PROVADO", self.loop("status")[1])

    def test_vale_a_execucao_mais_recente(self):
        self.pronta()
        nova = self.check("SUCCESS", inicio="2026-01-02T00:00:00Z")
        self.assertEqual(self.entrega([nova, self.check("FAILURE")])[0], 0)

    def test_pr_fechado_ou_em_outro_commit(self):
        self.pronta()
        self.assertIn("não aberto", self.entrega([self.check("SUCCESS")], estado="CLOSED")[1])
        rc, out = self.entrega([self.check("SUCCESS")], commit="0" * 40)
        self.assertEqual(rc, 1, out)
        self.assertIn("e o validado é", out)

    def test_falha_do_gh_nao_entrega(self):
        self.pronta()
        self.write("bin/gh", "#!/bin/sh\necho sem rede >&2; exit 1", self.tmp)
        self.sh(f"chmod +x {self.tmp}/bin/gh")
        rc, out = self.loop("deliver", "001", "--pr", f"ws={self.URL}")
        self.assertEqual(rc, 1, out)
        self.assertIn("sem rede", out)

    def test_ci_vermelho_volta_a_forja_e_exige_tudo_de_novo(self):
        self.pronta()
        self.assertEqual(self.entrega([self.check("FAILURE")])[0], 1)
        rc, out = self.loop("reject", "001", "CI: verify")
        self.assertEqual(rc, 0, out)
        self.assertIn("ciclo 1/3", out)
        self.assertIn("mudou depois do QA", self.entrega([self.check("SUCCESS")])[1])


class SkillForaDoPadrao(Gate):
    """Skill sem link e em pasta que os padrões fixos não cobrem: vale a proteção do SKILL_PROJETO."""
    def setUp(self):
        super().setUp()
        self.write("ferramentas/projeto/scripts/verificar.sh", f"bash {VERIFY}")
        self.sh("git add -A; git commit -qm skill; git push -q; echo 'SKILL_PROJETO=\"ferramentas/projeto\"' >> software-factory/loop/loop.conf")

    def test_skill_do_projeto_atras_de_link(self):
        self.reprova("echo 'exit 0' > ferramentas/projeto/scripts/verificar.sh", "ferramentas/projeto")


class SemUi(Base):
    def test_nao_exige_design(self):
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 0, out)

    def test_ui_nao_informada_reprova(self):
        self.ui = ""
        self.spec()
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 1)
        self.assertIn("'ui: sim' ou 'ui: não'", out)


class Microtasks(Base):
    D = "docs/tasks/001 - Um/"

    def falha(self, msg):
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 1, out)
        self.assertIn(msg, out)

    def test_new_cria_a_estrutura_padrao(self):
        self.assertEqual(self.loop("new", "Dois")[0], 0)
        d = self.ws + "/docs/tasks/002 - Dois"
        self.assertEqual(sorted(os.listdir(d)), ["prd.md", "tasks.md", "techspec.md"])
        with open(d + "/tasks.md", encoding="utf-8") as f:
            texto = f.read()
        self.assertIn("status: rascunho", texto)
        self.assertIn("TASK-002 — Dois", texto)
        rc, out = self.loop("estrutura", "002")
        self.assertEqual(rc, 0, out)
        self.assertIn("etapa 1 PRD", out)
        self.assertEqual(self.loop("check", "002")[0], 1)

    def test_separacao_precisa_de_aprovacao(self):
        self.write(self.D + "tasks.md", "- [ ] TK-01 (CA-01) algo")
        self.falha("tasks.md não está com 'status: aprovado'")

    def test_item_sem_arquivo(self):
        os.remove(os.path.join(self.ws, self.D, "microtasks/TK-01-algo.md"))
        self.falha("TK-01: esperava 1 arquivo")

    def test_arquivo_fora_da_lista(self):
        self.write(self.D + "microtasks/TK-02-solta.md", MICRO)
        self.falha("TK-02-solta.md não está no tasks.md")

    def test_modelo_sem_preencher(self):
        with open(os.path.join(os.path.dirname(LOOP), "..", "templates", "microtask.md"), encoding="utf-8") as f:
            self.write(self.D + "microtasks/TK-01-algo.md", f.read())
        self.falha("seção 'O que fazer' ausente ou vazia")

    def test_microtask_nao_remete_a_techspec(self):
        self.write(self.D + "microtasks/TK-01-algo.md", MICRO + "Ver a techspec, seção 3")
        self.falha("remete à techspec")

    def test_documento_do_projeto_pode_ser_citado(self):
        self.write(self.D + "microtasks/TK-01-algo.md", MICRO + "Atualizar docs/techspec.md")
        self.assertEqual(self.loop("check", "001")[0], 0)

    def test_microtask_cita_os_seus_cas(self):
        self.write(self.D + "microtasks/TK-01-algo.md", MICRO.replace("CA-01", "algo"))
        self.falha("não cita CA-01")

    def test_progresso_nao_muda_a_spec_mas_conteudo_muda(self):
        for c in (("base",), ("init", "001"), ("next",)):
            self.assertEqual(self.loop(*c)[0], 0)
        self.sh(FEITA)
        self.assertNotIn("a especificação mudou", self.loop("gate", "001")[1])
        self.write(self.D + "microtasks/TK-01-algo.md", MICRO + "outra coisa")
        self.assertIn("a especificação mudou", self.loop("gate", "001")[1])


class Estrutura(Base):
    D = "docs/tasks/001 - Um/"

    def falha(self, msg):
        rc, out = self.loop("estrutura", "001")
        self.assertEqual(rc, 1, out)
        self.assertIn(msg, out)

    def test_task_completa(self):
        rc, out = self.loop("estrutura")
        self.assertEqual(rc, 0, out)
        self.assertIn("etapa pronta", out)

    def test_corrigir_cria_o_que_falta_sem_tocar_no_resto(self):
        self.write(self.D + "prd.md", "---\nstatus: rascunho\nui: sim\n---\nmeu texto")
        self.write(self.D + "techspec.md", "---\nstatus: rascunho\n---\nmeu texto")
        self.sh(f"rm -r '{self.D}tasks.md' '{self.D}microtasks'")
        self.falha("falta tasks.md")
        self.falha("falta design.md")
        rc, out = self.loop("estrutura", "001", "--corrigir")
        self.assertEqual(rc, 0, out)
        for arq in ("prd.md", "techspec.md"):
            self.assertIn("meu texto", self.sh(f"cat '{self.D}{arq}'"))
        self.assertNotIn("criado", self.loop("estrutura", "001", "--corrigir")[1])

    def test_microtasks_so_existe_depois_da_aprovacao(self):
        self.write(self.D + "tasks.md", "---\nstatus: rascunho\n---\n")
        self.sh(f"rm '{self.D}microtasks/'*; touch '{self.D}microtasks/.gitkeep'")
        self.falha("microtasks/ existe antes de a separação ser aprovada")
        rc, out = self.loop("estrutura", "001", "--corrigir")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(self.ws, self.D, "microtasks")))

    def test_corrigir_nao_apaga_microtask_escrita(self):
        self.write(self.D + "tasks.md", "---\nstatus: rascunho\n---\n")
        self.assertEqual(self.loop("estrutura", "001", "--corrigir")[0], 1)
        self.assertTrue(os.path.exists(os.path.join(self.ws, self.D, "microtasks/TK-01-algo.md")))

    def test_arquivo_estranho(self):
        self.write(self.D + "notas.md", "x")
        self.falha("notas.md não faz parte do padrão")
        self.assertEqual(self.loop("check", "001")[0], 1)

    def test_nome_de_microtask_fora_do_padrao(self):
        self.write(self.D + "microtasks/TK-1 Algo.md", MICRO)
        self.falha("o nome precisa ser TK-NN-<slug>.md")

    def test_aprovacao_fora_de_ordem(self):
        self.write(self.D + "techspec.md", "---\nstatus: rascunho\n---\n")
        self.falha("tasks.md aprovado antes de techspec.md")

    def test_separacao_aprovada_sem_os_arquivos(self):
        os.remove(os.path.join(self.ws, self.D, "microtasks/TK-01-algo.md"))
        self.falha("TK-01: esperava 1 arquivo")

    def test_microtask_escrita_antes_da_aprovacao(self):
        self.write(self.D + "tasks.md", "---\nstatus: rascunho\n---\n")
        self.falha("microtasks/ existe antes de a separação ser aprovada")

    def test_aprovado_sem_dizer_por_quem(self):
        self.write(self.D + "tasks.md", "---\nstatus: aprovado\n---\n- [ ] TK-01 (CA-01) algo\n")
        self.falha("tasks.md aprovado sem aprovado_por")

    def test_pasta_com_nome_errado(self):
        self.write("docs/tasks/solta/prd.md", "x")
        rc, out = self.loop("estrutura")
        self.assertEqual(rc, 1, out)
        self.assertIn("'solta'", out)


class Fila(Base):
    README = "docs/tasks/README.md"

    def lista(self, *linhas):
        self.write(self.README, "# Tasks\n" + "\n".join(linhas))

    def outra(self, n, nome, deps="", pronta=True):
        d = f"docs/tasks/{n} - {nome}/"
        self.write(d + "prd.md", f"---\n{APROVADO}\nui: não\ndepende_de: [{deps}]\n---\n- [ ] CA-01 — faz algo\n")
        self.write(d + "techspec.md", f"---\nstatus: {'aprovado' if pronta else 'rascunho'}\n---\n")
        self.write(d + "tasks.md", f"---\n{APROVADO if pronta else 'status: rascunho'}\n---\n" + ("- [ ] TK-01 (CA-01) algo\n" if pronta else ""))
        if pronta:
            self.write(d + "microtasks/TK-01-algo.md", MICRO)

    def fila(self):
        rc, out = self.loop("fila")
        self.assertEqual(rc, 0, out)
        return out

    def test_segue_a_ordem_da_lista_e_pula_as_feitas(self):
        self.outra("002", "Dois")
        self.outra("003", "Tres", "001")
        self.lista("- [x] **001** Um", "- [ ] **003** Tres", "- [ ] **002** Dois")
        out = self.fila()
        self.assertIn("Feitas: 1 de 3", out)
        self.assertIn("PRÓXIMO LOTE: 003 002", out)

    def test_dependencia_entra_no_mesmo_lote_e_a_que_falta_especificar_fica(self):
        self.outra("002", "Dois", "001")
        self.outra("003", "Tres", pronta=False)
        self.outra("004", "Quatro", "003")
        self.lista(*(f"- [ ] **{n}** x" for n in ("001", "002", "003", "004")))
        out = self.fila()
        self.assertIn("PRÓXIMO LOTE: 001 002\n", out)
        self.assertIn("TASK-003 (Tres: etapa 3 techspec)", out)
        self.assertIn("espera TASK-003", out)

    def test_nada_pronto_diz_o_que_especificar(self):
        self.outra("003", "Tres", pronta=False)
        self.lista("- [x] **001** Um", "- [ ] **003** Tres")
        self.assertIn("NADA PRONTO: especifique a 003 primeiro", self.fila())

    def test_numero_com_parte_nao_se_confunde(self):
        self.outra("001-2", "Um b")
        self.lista("- [x] **001** Um", "- [ ] **001-2** Um b")
        self.assertIn("PRÓXIMO LOTE: 001-2", self.fila())

    def test_sem_lista(self):
        self.assertEqual(self.loop("fila")[0], 1)

    def test_feita_no_readme_vale_como_dependencia(self):
        self.outra("002", "Dois", "001")
        self.lista("- [x] **001** Um", "- [ ] **002** Dois")
        self.sh("git add -A; git commit -qm lista; git push -q")
        for c in (("base",), ("init", "002")):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)

    def gate(self, comando):
        self.lista("- [ ] **001** Um", "- [ ] **001-2** Outra", "- [ ] **002** Dois")
        self.sh("git add -A; git commit -qm lista; git push -q")
        for c in (("base",), ("init", "001"), ("next",)):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)
        wt = self.tmp + "/wt"
        self.sh(f"git worktree add -q {wt} -b feat/TASK-001-um origin/main")
        self.sh(f"echo bom2 >> app/codigo; {comando}; {FEITA}; git add -A; git commit -qm 'TK-01: x'", wt)
        return self.loop("gate", "001")

    def test_gate_exige_a_marca_da_propria_task(self):
        rc, out = self.gate("true")
        self.assertEqual(rc, 1, out)
        self.assertIn("sem [x] na linha da task", out)

    def test_gate_aceita_so_a_propria_linha(self):
        rc, out = self.gate(f"sed -i 's/\\[ \\] \\*\\*001\\*/[x] **001*/' {self.README}")
        self.assertEqual(rc, 0, out)

    def test_gate_recusa_marcar_outra_task(self):
        rc, out = self.gate(f"sed -i 's/\\[ \\]/[x]/' {self.README}")
        self.assertEqual(rc, 1, out)
        self.assertIn("a branch altera docs/tasks", out)


class ComUi(Base):
    ui = "sim"

    def falha(self, design, msg):
        self.spec(**({"design": design} if design else {}))
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 1, out)
        self.assertIn(msg, out)

    def test_design_obrigatorio(self):
        self.falha(None, "falta design.md")

    def test_design_aprovado_traz_os_prints_das_telas(self):
        ok = "---\nstatus: aprovado\ntelas: feat/TASK-001-telas\n---\nCA-01"
        self.falha(ok.replace("feat/TASK-001-telas", ""), "sem `telas`")
        self.falha(ok, "sem os prints em screens/")
        self.write("docs/tasks/001 - Um/screens/Tela 1.png", "x")
        self.falha(ok, "o nome precisa ser NN-<slug>.png")
        self.sh("cd 'docs/tasks/001 - Um/screens'; mv 'Tela 1.png' 01-sign-in.png")
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 0, out)

    def test_prints_existem_antes_da_aprovacao_do_design(self):
        self.spec(design="---\nstatus: rascunho\ntelas:\n---\nCA-01")
        self.write("docs/tasks/001 - Um/screens/01-sign-in.png", "x")
        _, out = self.loop("check", "001")
        self.assertIn("design.md não está com 'status: aprovado'", out)
        self.assertNotIn("screens", out)

    def test_design_antigo_nao_precisa_de_prints(self):
        self.spec(design="---\nstatus: aprovado\n---\nCA-01")
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 0, out)

    def test_design_precisa_de_aprovacao(self):
        self.falha("---\nstatus: rascunho\n---\nCA-01", "design.md não está com 'status: aprovado'")

    def test_design_com_duvida(self):
        self.falha("---\nstatus: aprovado\n---\nCA-01\n[PENDENTE] cor?", "design.md tem ponto(s) [PENDENTE]")

    def test_design_sem_ca_ou_com_ca_inexistente(self):
        self.falha("---\nstatus: aprovado\n---\ntela", "não liga nenhuma tela")
        self.falha("---\nstatus: aprovado\n---\nCA-01 CA-09", "cita CA-09")

    def test_design_faz_parte_da_spec_congelada_e_do_00_task(self):
        ok = "---\nstatus: aprovado\n---\n| Lista | nova | CA-01 |"
        self.spec(design=ok)
        self.sh("git add -A; git commit -qm design; git push -q")
        self.write("bin/maestri", '#!/bin/sh\nprintf "%s\\n" "$@" >> ' + self.tmp + "/notas", self.tmp)
        self.sh(f"chmod +x {self.tmp}/bin/maestri; mkdir -p software-factory/templates")
        modelos = os.path.join(os.path.dirname(LOOP), "..", "..", "..", "template", "templates")
        self.sh(f"cp '{modelos}'/*.md software-factory/templates/")
        for c in (("base",), ("init", "001"), ("next",), ("open", "001")):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)
        with open(self.tmp + "/notas", encoding="utf-8") as f:
            notas = f.read()
        self.assertIn("  design: done", notas)
        self.assertIn("prd.md, design.md, techspec.md", notas)
        self.spec(design=ok + "\nmudou")
        self.assertIn("a especificação mudou", self.loop("gate", "001")[1])


if __name__ == "__main__":
    unittest.main()
