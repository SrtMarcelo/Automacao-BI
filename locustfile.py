import os

from locust import HttpUser, between, task

LOCUST_USER = os.environ.get("LOCUST_USER")
LOCUST_PASSWORD = os.environ.get("LOCUST_PASSWORD")

if not LOCUST_USER or not LOCUST_PASSWORD:
    raise RuntimeError(
        "Defina as variáveis de ambiente LOCUST_USER e LOCUST_PASSWORD antes de rodar."
    )


class IndustrialUser(HttpUser):
    # Intervalo reduzido para simular alta carga industrial
    wait_time = between(0.1, 0.5)

    def on_start(self):
        self.headers = {}
        try:
            # /token usa OAuth2PasswordRequestForm: espera formulário, não JSON
            with self.client.post(
                "/token",
                data={"username": LOCUST_USER, "password": LOCUST_PASSWORD},
                catch_response=True,
            ) as resposta:
                if resposta.status_code == 200:
                    token = resposta.json().get("access_token")
                    if token:
                        self.headers = {"Authorization": f"Bearer {token}"}
                        resposta.success()
                    else:
                        resposta.failure("Resposta sem access_token")
                else:
                    resposta.failure(f"Falha no login: {resposta.status_code}")
        except Exception as e:
            print(f"Erro de conexão no login: {e}")

    @task(3)
    def listar_pesagens(self):
        if "Authorization" in self.headers:
            self.client.get("/pesagens", headers=self.headers)
        else:
            self.environment.events.request.fire(
                request_type="GET",
                name="/pesagens (Sem Token)",
                response_time=0,
                response_length=0,
                exception=Exception("Usuário sem token de autorização"),
            )
