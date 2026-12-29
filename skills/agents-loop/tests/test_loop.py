"""Testes do loop.py em repositórios descartáveis. Rodar: python3 -m unittest discover -s skills/agents-loop/tests"""
import os, shutil, subprocess, sys, tempfile, unittest

LOOP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "loop.py")
VERIFY = "app/.agents/skills/qc/verify.sh"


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
        self.write(d + "prd.md", f"---\nstatus: aprovado\nui: {self.ui}\n---\n- [ ] CA-01 — faz algo\n")
        self.write(d + "techspec.md", "---\nstatus: aprovado\n---\n")
        self.write(d + "microtasks.md", "- [ ] TK-01 (CA-01) algo\n")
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
    def gate(self, cmd):
        for c in (("base",), ("init", "001"), ("next",)):
            rc, out = self.loop(*c)
            self.assertEqual(rc, 0, out)
        wt = self.tmp + "/wt"
        self.sh(f"git worktree add -q {wt} -b feat/TASK-001-um origin/main")
        self.sh(f"{cmd}; git add -A; git commit -qm 'TASK-001 TK-01: x'", wt)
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


class ComUi(Base):
    ui = "sim"

    def falha(self, design, msg):
        self.spec(**({"design": design} if design else {}))
        rc, out = self.loop("check", "001")
        self.assertEqual(rc, 1, out)
        self.assertIn(msg, out)

    def test_design_obrigatorio(self):
        self.falha(None, "falta design.md")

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
