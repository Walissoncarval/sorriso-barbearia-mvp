# Sorriso Barbearia — MVP de Autoagendamento Web (WCAG 2.1 AA)

Aplicação web *mobile-first* desenvolvida em **Python (FastAPI + SQLAlchemy)** e **HTML/Tailwind CSS** para solucionar choques de horário (*overbooking*), interrupções durante os cortes e faltas (*no-show*) na **Sorriso Barbearia** (Shopping Jardim Botânico, 1º Andar, Sala 114).

## Como executar localmente
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
