from locust import HttpUser, between, task


class IndustrialUser(HttpUser):
    wait_time = between(0.1, 0.5)

    def on_start(self):
        self.headers = {}

        # Faz o pedido para obter o token
        resposta = self.client.post(
            "/token", json={"username": "maria", "password": "Teste-Segura-9"}
        )

        if resposta.status_code == 200:
            token = resposta.json().get("access_token")
            self.headers = {"Authorization": f"Bearer {token}"}
        else:
            print(
                f"FALHA NO LOGIN: Status {resposta.status_code} - Resposta: {resposta.text}"
            )

    @task(3)
    def listar_pesagens(self):
        if "Authorization" in self.headers:
            self.client.get("/pesagens", headers=self.headers)
