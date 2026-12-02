from sqlalchemy import Column, Integer, String, Float, UniqueConstraint
from app.database import Base


class Servico(Base):
    __tablename__ = "servicos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    duracao_min = Column(Integer, nullable=False)
    preco = Column(Float, nullable=False)


class Agendamento(Base):
    __tablename__ = "agendamentos"

    id = Column(Integer, primary_key=True, index=True)
    protocolo = Column(String(20), unique=True, nullable=False)
    cliente_nome = Column(String(100), nullable=False)
    cliente_whatsapp = Column(String(20), nullable=False)
    servico_nome = Column(String(100), nullable=False)
    barbeiro_nome = Column(String(100), nullable=False)
    data = Column(String(10), nullable=False)
    horario = Column(String(5), nullable=False)
    status = Column(String(20), default="Confirmado", nullable=False)

    __table_args__ = (
        UniqueConstraint("barbeiro_nome", "data", "horario", name="uix_barbeiro_data_horario"),
    )
