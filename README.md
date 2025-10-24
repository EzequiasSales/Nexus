# 🏆 Skills & Ranking — Django App

Sistema para ranking de colaboradores com **skills (1–5)**, **autoavaliação x líder**, **feedbacks (positivos/negativos)**, **advertências/suspensões**, **recomendações de treinamento**, **competição entre CDs** e **painel simples**.

## 📦 Como ligar (rodar)

### 1) Com Python (venv) + Postgres local ou Docker
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# (opcional) subir Postgres com Docker
docker compose up -d
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Acesse:
- Site: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/
- API Docs: http://127.0.0.1:8000/api/docs/

### 2) Sem Docker (usando Postgres existente)
Ajuste as variáveis no `.env` ou ambiente: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.

## 👤 Fluxo básico
1. No **Admin** cadastre CDs, Skills e Trainings.
2. Associe usuários a um CD no **Profile** (criado automaticamente ao salvar usuário via Admin).
3. Crie **UserSkillLevel** (nível, leader_rating, self_rating, feedback textual).
4. Registre **Feedbacks** e **Ações Disciplinares** (impactam o score).
5. Veja o **Top 5** em `/leaderboard/` e a **competição entre CDs** na home `/`.

## 🧮 Score
- Soma leader_rating (>0) senão usa level.
- Penalidades: subtrai penalty_points de ações ativas.
- Bônus: +2 por feedback positivo, -1 por negativo.
> Edite em `talents/services/ranking.py`.

## 🔌 Endpoints
- `GET /api/skills/`
- `GET /api/user-skill-levels/my/`
- `GET /api/ranking/user-score/<user_id>/`
- `GET /api/ranking/top5/<dc_id>/`
- `GET /api/ranking/dc-competition/`
- `POST /api/ranking/auto-recommend/`

## ✅ Próximos passos sugeridos
- JWT (djangorestframework-simplejwt) para SPA/app.
- Telas de avaliação e autoavaliação dedicadas (forms rápidos).
- Import/export CSV e gráficos.
