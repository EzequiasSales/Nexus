import random
from typing import Dict, List

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from talents.models import (
    Badge,
    DistributionCenter,
    LeadershipAssignment,
    Profile,
    ProgressEvent,
    Sector,
    Skill,
    TalentOpening,
    UserBadge,
    UserSkillLevel,
)


class Command(BaseCommand):
    """
    Popula o ambiente com dados demo (5 CDs, 50 colaboradores, skills, badges, pipeline)
    ou remove tudo quando executado com --clear.
    """

    help = "Cria ou remove o dataset de demonstração do Nexus."

    PASSWORD = "Nexus123!"
    USER_PREFIX = "demo_"
    DEPARTMENTS = ["Operacoes", "Planejamento", "Gente & Gestao"]
    DC_DATA = [
        ("CD01", "Nexus Norte", ["Recebimento", "Expedicao", "Auditoria"]),
        ("CD02", "Nexus Sudeste", ["Planejamento", "Qualidade", "Expedicao"]),
        ("CD03", "Nexus Centro", ["E-commerce", "Last Mile", "Suprimentos"]),
        ("CD04", "Nexus Sul", ["Recebimento", "Planejamento", "Inventario"]),
        ("CD05", "Nexus Nordeste", ["Cross-docking", "Transportes", "Customer Success"]),
    ]
    SECTOR_DESCRIPTIONS = {
        "Recebimento": "Conferencia de notas, apontamentos e tratativas de avarias.",
        "Expedicao": "Roteirizacao, checklist e liberacao final das cargas.",
        "Auditoria": "Inventario, compliance e report de shrink.",
        "Planejamento": "Capacidade, S&OP e indicadores corporativos.",
        "Qualidade": "Investigacao de desvios e treinamento de POPs.",
        "E-commerce": "Picking fracionado e embalagem premium.",
        "Last Mile": "Operacao urbana e relacionamento com cliente final.",
        "Suprimentos": "Compras de insumos e homologacao de fornecedores.",
        "Inventario": "Contagens ciclicas e ajustes fiscais.",
        "Cross-docking": "Fluxos rapidos sem armazenagem.",
        "Transportes": "Gestao de frota, combustivel e ocorrencias.",
        "Customer Success": "Interface com clientes estrategicos e health score.",
    }
    SKILL_MAP = {
        "Recebimento": [
            ("Recebimento > Conferencia > GEMCO", "Dominio total do modulo de notas GEMCO."),
            ("Recebimento > Conferencia > WMS", "Executa ajustes RF e abre tarefas corretivas."),
            ("Recebimento > Seguranca > NR11", "Opera empilhadeiras e paleteiras com seguranca."),
            ("Recebimento > Divergencias > Analise", "Investiga volumes com avaria ou falta."),
            ("Recebimento > Dock Scheduler", "Planeja janelas de descarga em tempo real."),
        ],
        "Expedicao": [
            ("Expedicao > Roteirizacao > TMS", "Orquestra docas e janelas pelo TMS."),
            ("Expedicao > Checklist > Carregamento", "Garante lacres e checklist de seguranca."),
            ("Expedicao > Monitoramento", "Acompanha tracking e alerta desvios."),
            ("Expedicao > KPI > On Time Delivery", "Mantem entregas dentro do SLA."),
        ],
        "Planejamento": [
            ("Planejamento > Analytics > PowerBI", "Constrói dashboards corporativos."),
            ("Planejamento > Capacity", "Simula cenarios e escalas."),
            ("Planejamento > Forecast", "Alinha previsao de vendas x operacao."),
            ("Planejamento > S&OP", "Facilita o forum mensal de S&OP."),
        ],
        "Qualidade": [
            ("Qualidade > Auditoria > ISO", "Aplica checklists ISO 9001."),
            ("Qualidade > Investigacao", "Conduz 5 porques e Ishikawa."),
            ("Qualidade > POP Trainer", "Cria e replica procedimentos padronizados."),
        ],
        "Auditoria": [
            ("Auditoria > Inventario > Ciclo", "Executa contagens ciclicas e rotativas."),
            ("Auditoria > Compliance SOX", "Valida politicas e segrega funcoes."),
            ("Auditoria > Shrink Control", "Reporta perdas e coordenada planos."),
        ],
        "E-commerce": [
            ("E-commerce > Picking > Wave", "Estrutura ondas inteligentes de separacao."),
            ("E-commerce > Embalagem Premium", "Define kits e experiencia do cliente."),
            ("E-commerce > Same Day", "Garante SLA de envio no mesmo dia."),
        ],
        "Last Mile": [
            ("Last Mile > Roteirizacao Urbana", "Optimiza rotas densas e restritas."),
            ("Last Mile > Customer Care", "Resolve incidentes de entrega."),
            ("Last Mile > Hub Lead", "Desenha micro hubs regionais."),
        ],
        "Suprimentos": [
            ("Suprimentos > Negociacao", "Conduz SLAs e reajustes."),
            ("Suprimentos > MRP", "Planeja materiais criticos."),
            ("Suprimentos > Homologacao", "Avalia novos fornecedores."),
        ],
        "Inventario": [
            ("Inventario > Ajustes Fiscais", "Analisa impactos tributarios."),
            ("Inventario > KPI", "Publica aging e acuracia."),
            ("Inventario > Auditoria Spot", "Aciona contagens imediatas."),
        ],
        "Cross-docking": [
            ("Cross-docking > Slotting", "Equilibra docas e prioridades."),
            ("Cross-docking > Monitoramento", "Integra carregamentos express."),
            ("Cross-docking > Gate Control", "Controla fluxo entrada/saida."),
        ],
        "Transportes": [
            ("Transportes > Manutencao", "Controla revisoes de frota."),
            ("Transportes > Auditoria de Frete", "Confere tabelas e ocorrencias."),
            ("Transportes > Telemetria", "Analisa comportamento e consumo."),
        ],
        "Customer Success": [
            ("Customer Success > Onboarding", "Implanta clientes novos."),
            ("Customer Success > NPS", "Monitora satisfacao e feedback."),
            ("Customer Success > Health Score", "Classifica contas de risco."),
        ],
    }
    BADGES = [
        ("Guardiao do WMS", 20),
        ("Sniper de KPI", 15),
        ("Mentor Nexus", 25),
    ]

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Remove todos os dados gerados pelo seed_demo (ideal para homologacao).",
        )

    # ------------------------------------------------------------------ main
    def handle(self, *args, **options):
        if options.get("clear"):
            self.clear_demo()
            self.stdout.write(self.style.WARNING("Dados demo removidos."))
            return

        self.clear_demo()
        rng = random.Random(42)
        self.user_model = get_user_model()

        dcs = self._create_distribution_centers()
        sectors = self._create_sectors(dcs)
        skills = self._create_skills()
        badges = self._create_badges()

        users = self._create_users(dcs, sectors, rng)
        self._assign_leadership(users)
        self._assign_skills(users, skills, rng)
        self._assign_badges(users, badges, rng)
        self._create_talent_openings(dcs, skills, rng)

        self.stdout.write(
            self.style.SUCCESS(
                "Demo pronta! Usuarios demo_01 ... demo_50 criados (senha Nexus123!)."
            )
        )
        self.stdout.write("Use `python manage.py seed_demo --clear` para remover os dados.")

    # ------------------------------------------------------------------ clear
    def clear_demo(self):
        User = get_user_model()
        username_prefix = self.USER_PREFIX
        demo_profiles = Profile.objects.filter(user__username__startswith=username_prefix)
        ProgressEvent.objects.filter(profile__in=demo_profiles).delete()
        UserBadge.objects.filter(profile__in=demo_profiles).delete()
        UserSkillLevel.objects.filter(user__username__startswith=username_prefix).delete()
        LeadershipAssignment.objects.filter(leader__username__startswith=username_prefix).delete()
        LeadershipAssignment.objects.filter(member__username__startswith=username_prefix).delete()
        TalentOpening.objects.filter(
            distribution_center__code__in=[code for code, *_ in self.DC_DATA]
        ).delete()

        # remove perfis (limpa M2M com setores) antes de apagar os usuarios
        demo_profiles.delete()
        self.user_model = User
        User.objects.filter(username__startswith=username_prefix).delete()

        Badge.objects.filter(name__in=[name for name, _ in self.BADGES]).delete()
        Skill.objects.filter(category__in=self._all_skill_categories()).delete()
        Sector.objects.filter(
            name__in={name for _, __, names in self.DC_DATA for name in names}
        ).delete()
        DistributionCenter.objects.filter(code__in=[code for code, *_ in self.DC_DATA]).delete()

    # ------------------------------------------------------------------ helpers
    def _create_distribution_centers(self) -> Dict[str, DistributionCenter]:
        dc_objs = {}
        for code, name, _ in self.DC_DATA:
            dc, _ = DistributionCenter.objects.get_or_create(code=code, defaults={"name": name})
            dc.name = name
            dc.save()
            dc_objs[code] = dc
        return dc_objs

    def _create_sectors(self, dcs: Dict[str, DistributionCenter]) -> Dict[str, List[Sector]]:
        sector_map: Dict[str, List[Sector]] = {}
        for code, _, sector_names in self.DC_DATA:
            dc = dcs[code]
            bundle = []
            for name in sector_names:
                sector, _ = Sector.objects.get_or_create(
                    name=name,
                    distribution_center=dc,
                    defaults={"description": self.SECTOR_DESCRIPTIONS.get(name, "")},
                )
                bundle.append(sector)
            sector_map[code] = bundle
        return sector_map

    def _all_skill_categories(self) -> List[str]:
        return [category for skills in self.SKILL_MAP.values() for category, _ in skills]

    def _create_skills(self) -> Dict[str, List[Skill]]:
        skill_map: Dict[str, List[Skill]] = {}
        for sector, skills in self.SKILL_MAP.items():
            skill_map[sector] = []
            for category, description in skills:
                name = category.split(">")[-1].strip()
                skill, _ = Skill.objects.get_or_create(
                    name=name,
                    category=category,
                    defaults={"description": description},
                )
                skill_map[sector].append(skill)
        return skill_map

    def _create_badges(self) -> List[Badge]:
        badges = []
        for name, points in self.BADGES:
            badge, _ = Badge.objects.get_or_create(name=name, defaults={"points": points})
            badges.append(badge)
        return badges

    def _create_users(self, dcs, sectors, rng) -> List[Dict]:
        User = get_user_model()
        roles_cycle = Profile.ROLE_PATH * 5
        leader_roles = {"lider", "supervisor", "coordenador", "gerente"}
        first_names = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Giulia", "Henrique", "Isabela", "Jonas"]
        last_names = ["Souza", "Lima", "Santos", "Oliveira", "Ferraz", "Almeida", "Correia", "Silva", "Araujo", "Mendes"]

        generated = []
        for idx in range(50):
            first = first_names[idx % len(first_names)]
            last = last_names[(idx // len(first_names)) % len(last_names)]
            username = f"{self.USER_PREFIX}{idx+1:02d}"
            email = f"{username}@nexus.demo"
            role = roles_cycle[idx]

            user, created = User.objects.get_or_create(username=username, defaults={"email": email})
            if created:
                user.set_password(self.PASSWORD)
                user.first_name = first
                user.last_name = last
                user.save()

            dc = list(dcs.values())[idx % len(dcs)]
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.dc = dc
            profile.role = role
            profile.department = rng.choice(self.DEPARTMENTS)
            profile.is_leader = role in leader_roles
            profile.can_manage_all_dcs = role in {"coordenador", "gerente"}
            profile.progress_points = rng.randint(120, 1600)
            profile.bio = f"Especialista em {profile.role.title()} no {dc.name}"
            profile.save()

            available = sectors[dc.code]
            qty = 2 if len(available) > 1 else 1
            chosen = rng.sample(available, k=qty)
            profile.sectors.set(chosen)

            generated.append(
                {
                    "user": user,
                    "profile": profile,
                    "dc": dc,
                    "sectors": chosen,
                    "is_leader": profile.is_leader,
                }
            )
        return generated

    def _assign_leadership(self, users_info):
        leaders_by_dc: Dict[str, List] = {}
        followers = []
        for info in users_info:
            dc_code = info["dc"].code
            if info["is_leader"]:
                leaders_by_dc.setdefault(dc_code, []).append(info["user"])
            else:
                followers.append(info)

        for info in followers:
            dc_code = info["dc"].code
            leaders = leaders_by_dc.get(dc_code)
            if not leaders:
                continue
            leader = leaders[len(leaders_by_dc.get(dc_code, [])) % len(leaders)]
            LeadershipAssignment.objects.update_or_create(
                leader=leader,
                member=info["user"],
                defaults={"active": True, "created_by": leader},
            )

    def _assign_skills(self, users_info, skills_by_sector, rng):
        for info in users_info:
            pool = []
            for sector in info["sectors"]:
                pool.extend(skills_by_sector.get(sector.name, []))
            if not pool:
                continue
            qty = min(len(pool), 3)
            for skill in rng.sample(pool, k=qty):
                base_level = rng.randint(2, 5)
                leader_rating = base_level if info["is_leader"] else rng.choice([0, base_level - 1])
                UserSkillLevel.objects.update_or_create(
                    user=info["user"],
                    skill=skill,
                    defaults={
                        "level": base_level,
                        "leader_rating": max(0, leader_rating),
                        "self_rating": max(1, base_level - 1),
                        "feedback": "Ciclo demo carregado automaticamente.",
                    },
                )

    def _assign_badges(self, users_info, badges, rng):
        for info in users_info:
            if rng.random() < 0.35:
                badge = rng.choice(badges)
                UserBadge.objects.get_or_create(
                    profile=info["profile"],
                    badge=badge,
                    defaults={"notes": "Reconhecimento automatico demo."},
                )

    def _create_talent_openings(self, dcs, skills_by_sector, rng):
        for code, _, sector_names in self.DC_DATA:
            dc = dcs[code]
            for sector_name in sector_names[:2]:
                sector_skills = skills_by_sector.get(sector_name, [])
                if not sector_skills:
                    continue
                skill = rng.choice(sector_skills)
                TalentOpening.objects.get_or_create(
                    title=f"{sector_name} - Referencia {skill.name}",
                    distribution_center=dc,
                    sector=Sector.objects.get(name=sector_name, distribution_center=dc),
                    skill=skill,
                    defaults={
                        "desired_level": rng.randint(3, 5),
                        "priority": rng.choice(["alta", "media"]),
                        "status": rng.choice(["mapeando", "entrevistando"]),
                        "notes": "Oportunidade criada para demonstrar o pipeline.",
                        "deadline": None,
                        "created_by": self._first_leader_in_dc(code),
                    },
                )

    def _first_leader_in_dc(self, code):
        profile = Profile.objects.filter(dc__code=code, is_leader=True).first()
        if profile:
            return profile.user
        return self.user_model.objects.filter(username__startswith=self.USER_PREFIX).first()
