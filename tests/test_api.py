import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db

SQLALCHEMY_TEST_URL = "sqlite:///./test_sorriso.db"
engine_test = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def limpar_banco():
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)
    yield


def test_carregar_frontend_e_catalogo():
    res_html = client.get("/")
    assert res_html.status_code == 200
    assert "Sorriso Barbearia" in res_html.text

    res_cat = client.get("/api/catalogo")
    assert res_cat.status_code == 200
    dados = res_cat.json()
    assert len(dados["servicos"]) == 3
    assert "Carlos Eduardo 'Sorriso'" in dados["barbeiros"]


def test_fluxo_agendamento_e_bloqueio_overbooking():
    payload = {
        "cliente_nome": "Rafael Almeida",
        "cliente_whatsapp": "(61) 99812-3456",
        "servico_nome": "Corte Social",
        "barbeiro_nome": "Carlos Eduardo 'Sorriso'",
        "data": "2026-11-28",
        "horario": "09:30",
    }
    res1 = client.post("/api/agendamentos", json=payload)
    assert res1.status_code == 201
    assert res1.json()["protocolo"].startswith("SB-")

    res2 = client.post("/api/agendamentos", json=payload)
    assert res2.status_code == 409
    assert "acabou de ser reservado" in res2.json()["detail"]

    res_hor = client.get(
        "/api/horarios",
        params={"barbeiro_nome": "Carlos Eduardo 'Sorriso'", "data": "2026-11-28"},
    )
    mapa = {h["horario"]: h["disponivel"] for h in res_hor.json()}
    assert mapa["09:30"] is False
    assert mapa["10:00"] is True


def test_sanitizacao_xss_e_validacao_entrada():
    payload_xss = {
        "cliente_nome": "<script>alert('xss')</script>João",
        "cliente_whatsapp": "61999998888",
        "servico_nome": "Barba Modelada",
        "barbeiro_nome": "Lucas Mendes",
        "data": "2026-11-28",
        "horario": "10:00",
    }
    res = client.post("/api/agendamentos", json=payload_xss)
    assert res.status_code == 201
    assert "<script>" not in res.json()["cliente_nome"]
    assert "&lt;script&gt;" in res.json()["cliente_nome"]

    payload_invalido = {**payload_xss, "cliente_whatsapp": "123", "horario": "10:30"}
    res_err = client.post("/api/agendamentos", json=payload_invalido)
    assert res_err.status_code == 422


def test_autenticacao_jwt_e_painel_barbeiro():
    res_sem_token = client.get("/api/admin/agenda?data=2026-11-28")
    assert res_sem_token.status_code in (401, 403)

    res_login_err = client.post("/api/auth/login", json={"usuario": "sorriso", "senha": "errada"})
    assert res_login_err.status_code == 401

    res_login = client.post("/api/auth/login", json={"usuario": "sorriso", "senha": "sala114mvp"})
    assert res_login.status_code == 200
    token = res_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ag = client.post(
        "/api/agendamentos",
        json={
            "cliente_nome": "Marcos Silva",
            "cliente_whatsapp": "(61) 98888-7777",
            "servico_nome": "Corte + Barba",
            "barbeiro_nome": "Carlos Eduardo 'Sorriso'",
            "data": "2026-11-28",
            "horario": "14:00",
        },
    ).json()

    res_agenda = client.get("/api/admin/agenda?data=2026-11-28", headers=headers)
    assert res_agenda.status_code == 200
    assert len(res_agenda.json()) == 1

    res_patch = client.patch(
        f"/api/admin/agendamentos/{ag['id']}",
        json={"status": "Concluido"},
        headers=headers,
    )
    assert res_patch.status_code == 200
    assert res_patch.json()["status"] == "Concluido"
