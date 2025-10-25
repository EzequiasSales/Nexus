# Nexus – Radar de Talentos

Plataforma em Django para mapear skills, rankear colaboradores, conduzir avaliações de líderes e apoiar recrutamento interno entre centros de distribuição.

## Requisitos e stack

- Python 3.11+
- Pip / venv
- SQLite (default) ou Postgres

## Subindo o projeto

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

URLs padrão:

- Aplicação: http://127.0.0.1:8000/
- Admin (totalmente em pt-BR): http://127.0.0.1:8000/admin/
- Documentação API: http://127.0.0.1:8000/api/docs/

> Use as variáveis `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` caso queira Postgres.

## Demo rápida

Para popular **5 centros**, **50 colaboradores**, árvore de skills (com ícones e desbloqueios), badges e pipeline de talentos execute:

```bash
python manage.py seed_demo
```

O script gera usuários `demo_01 ... demo_50` (senha padrão `Nexus123!`), distribui líderes, delegações, skills como *Recebimento > Dock Scheduler*, *Expedição > KPI > On Time Delivery*, *Customer Success > Health Score*, badges e vagas já em andamento. Ao final, use essas credenciais para explorar o painel como se fosse uma operação real.

Precisou limpar o ambiente?

```bash
python manage.py seed_demo --clear
```

Isso remove todo o dataset criado pelo comando acima (ideal para homologação ou antes de importar dados reais).

> Quer customizar o seed? Edite `talents/management/commands/seed_demo.py`. Os blocos `DC_DATA`, `SKILL_MAP`, `BADGES` e `DEPARTMENTS` controlam o que é criado.

## Fluxo principal

1. **Admin** – cadastre Centros (CD), Setores e Skills (use `>` na categoria para gerar subníveis ex.: `Recebimento > GEMCO`).
2. **Usuários** – crie usuários, associe ao CD no Profile e marque `is_leader` quando necessário.
3. **Painel do Líder** – delegue colaboradores para líderes, crie setores, skills e oportunidades de talento. Ajuste XP com premiação/penalidade.
4. **Avaliar colaborador** – atribua skills, nivele líder x auto, distribua medalhas e veja histórico de XP + vagas compatíveis.
5. **Home / Leaderboard** – acompanhe ranking global, pipeline e campeonato entre centros.

## Principais módulos

- `talents/models.py` – modelos (Profile, Skill, LeadershipAssignment, ProgressEvent, TalentOpening…)
- `talents/services/insights.py` – árvore de skills, heatmaps, snapshots
- `talents/services/ranking.py` – cálculo de pontuação
- `talents/forms.py` – formulários do painel (delegação, abertura de vaga, ajuste de XP, etc.)
- `talents/web_views.py` – views web com contexto completo para templates

## Tutoriais essenciais

### 1. Delegando colaboradores
1. Garanta que o líder tenha `profile.is_leader = True`.
2. Acesse “Painel do líder” → formulário **Delegar colaborador**.
3. Escolha colaborador, novo líder e descreva contexto. O histórico registra um evento manual de XP.

### 2. Criando oportunidades de talento
1. No painel, use o formulário **Nova oportunidade**.
2. Informe skill alvo, nível desejado, prioridade e deadline.
3. O pipeline exibe até 3 colaboradores do seu time com melhor fit (comparando nível líder x necessidade).

### 3. Avaliando colaboradores
1. Clique em “Gerenciar” no card de cada colaborador.
2. Ajuste níveis do líder, escreva feedbacks e adicione skills novas.
3. Distribua medalhas, aplique prêmio/penalidade de XP e veja histórico.
4. A seção “Oportunidades alinhadas” mostra vagas que pedem skills já dominadas.

### 4. Atualizando a árvore de skills
1. No admin, crie novas `Skill` definindo `categoria` como caminho (`Setor > Subarea > Especialidade`).
2. A tela “Árvore de skills” renderiza cada categoria como coluna com ícones/hex.

## Testes rápidos

```bash
python manage.py check
python manage.py runserver
```

## Próximos passos sugeridos

- Aplicar autenticação JWT para consumir a API externamente.
- Criar dashboards específicos para RH (export CSV, gráficos).
- Integração com LMS para marcar treinamentos concluídos automaticamente.
- `python manage.py seed_demo` cria 5 centros, 50 colaboradores, liderança e pipeline exemplo.
- `python manage.py seed_demo --clear` remove os dados gerados (útil em homologação).
