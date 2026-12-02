import html
import re
from pydantic import BaseModel, Field, field_validator


class AgendamentoCreate(BaseModel):
    cliente_nome: str = Field(..., min_length=2, max_length=100)
    cliente_whatsapp: str = Field(..., min_length=10, max_length=20)
    servico_nome: str = Field(..., min_length=2, max_length=100)
    barbeiro_nome: str = Field(..., min_length=2, max_length=100)
    data: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    horario: str = Field(..., pattern=r"^\d{2}:\d{2}$")

    @field_validator("cliente_nome", "servico_nome", "barbeiro_nome")
    @classmethod
    def sanitizar_texto(cls, valor: str) -> str:
        limpo = html.escape(valor.strip())
        if not limpo:
            raise ValueError("Campo obrigatório não pode ser vazio.")
        return limpo

    @field_validator("cliente_whatsapp")
    @classmethod
    def validar_whatsapp(cls, valor: str) -> str:
        digitos = re.sub(r"\D", "", valor)
        if len(digitos) < 10 or len(digitos) > 11:
            raise ValueError("Informe um WhatsApp válido com DDD (10 ou 11 dígitos).")
        return html.escape(valor.strip())


class AgendamentoResponse(BaseModel):
    id: int
    protocolo: str
    cliente_nome: str
    cliente_whatsapp: str
    servico_nome: str
    barbeiro_nome: str
    data: str
    horario: str
    status: str

    class Config:
        from_attributes = True


class StatusUpdate(BaseModel):
    status: str = Field(..., pattern=r"^(Confirmado|Concluido|Falta|Cancelado)$")
