from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import Base, engine, get_db
from app import models, schemas, auth

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sorriso Barbearia API", version="1.0.0")

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

HORARIOS_PADRAO = ["09:00", "09:30", "10:00", "10:30", "11:00", "14:00", "14:30", "15:00"]


@app.get("/", include_in_schema=False)
def servir_frontend():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/catalogo")
def obter_catalogo():
    return {
        "barbearia": "Sorriso Barbearia — Shopping Jardim Botânico, 1º Andar, Sala 114",
        "servicos": [
            {"id": 1, "nome": "Corte Social", "duracao_min": 30, "preco": 40.0},
            {"id": 2, "nome": "Barba Modelada", "duracao_min": 30, "preco": 35.0},
            {"id": 3, "nome": "Corte + Barba", "duracao_min": 45, "preco": 70.0},
        ],
        "barbeiros": ["Carlos Eduardo 'Sorriso'", "Lucas Mendes"],
    }


@app.get("/api/horarios")
def listar_horarios(barbeiro_nome: str, data: str, db: Session = Depends(get_db)):
    ocupados = (
        db.query(models.Agendamento)
        .filter(
            models.Agendamento.barbeiro_nome == barbeiro_nome,
            models.Agendamento.data == data,
            models.Agendamento.status != "Cancelado",
        )
        .all()
    )
    set_ocupados = {item.horario for item in ocupados}
    return [
        {"horario": h, "disponivel": h not in set_ocupados}
        for h in HORARIOS_PADRAO
    ]


@app.post("/api/agendamentos", response_model=schemas.AgendamentoResponse, status_code=201)
def criar_agendamento(dados: schemas.AgendamentoCreate, db: Session = Depends(get_db)):
    if dados.horario not in HORARIOS_PADRAO:
        raise HTTPException(status_code=400, detail="Horário fora da grade de atendimento.")

    cancelado = (
        db.query(models.Agendamento)
        .filter(
            models.Agendamento.barbeiro_nome == dados.barbeiro_nome,
            models.Agendamento.data == dados.data,
            models.Agendamento.horario == dados.horario,
            models.Agendamento.status == "Cancelado",
        )
        .first()
    )
    if cancelado:
        db.delete(cancelado)
        db.commit()

    total = db.query(models.Agendamento).count() + 201
    novo = models.Agendamento(
        protocolo=f"SB-{total}",
        cliente_nome=dados.cliente_nome,
        cliente_whatsapp=dados.cliente_whatsapp,
        servico_nome=dados.servico_nome,
        barbeiro_nome=dados.barbeiro_nome,
        data=dados.data,
        horario=dados.horario,
        status="Confirmado",
    )
    db.add(novo)
    try:
        db.commit()
        db.refresh(novo)
        return novo
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este horário acabou de ser reservado por outro cliente. Escolha outro horário.",
        )


@app.post("/api/auth/login")
def login_barbeiro(credenciais: dict):
    usuario = credenciais.get("usuario", "")
    senha = credenciais.get("senha", "")
    if usuario == "sorriso" and senha == "sala114mvp":
        return {"access_token": auth.criar_token_barbeiro(usuario), "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Credenciais inválidas.")


@app.get("/api/admin/agenda", response_model=list[schemas.AgendamentoResponse])
def listar_agenda_admin(
    data: str,
    db: Session = Depends(get_db),
    barbeiro: str = Depends(auth.verificar_token_barbeiro),
):
    return (
        db.query(models.Agendamento)
        .filter(models.Agendamento.data == data)
        .order_by(models.Agendamento.horario.asc())
        .all()
    )


@app.patch("/api/admin/agendamentos/{agendamento_id}", response_model=schemas.AgendamentoResponse)
def atualizar_status_agendamento(
    agendamento_id: int,
    body: schemas.StatusUpdate,
    db: Session = Depends(get_db),
    barbeiro: str = Depends(auth.verificar_token_barbeiro),
):
    ag = db.query(models.Agendamento).filter(models.Agendamento.id == agendamento_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado.")
    ag.status = body.status
    db.commit()
    db.refresh(ag)
    return ag
