from locust import HttpUser, between, task


class IndustrialUser(HttpUser):
    # Intervalo reduzido para simular alta carga industrial
    wait_time = between(0.1, 0.5)

    def on_start(self):
        self.headers = {}
        try:
            # Autenticação no FastAPI (/token) para obter o token JWT
            resposta = self.client.post(
                "/token", json={"username": "maria", "password": "Teste-Segura-9"}
            )

            if resposta.status_code == 200:
                data = resposta.json()
                token = data.get("access_token")
                if token:
                    self.headers = {"Authorization": f"Bearer {token}"}
            else:
                resposta.failure(f"Falha no login: {resposta.status_code}")
        except Exception as e:
            print(f"Erro de conexão no login: {e}")

    @task(3)
    def listar_pesagens(self):
        if "Authorization" in self.headers:
            self.client.get("/pesagens", headers=self.headers)
        else:
            self.client.environment.events.request.fire(
                request_type="GET",
                name="/pesagens (Sem Token)",
                response_time=0,
                exception=Exception("Usuário sem token de autorização"),
            )
