"""Cadastra um usuário da API. A senha é pedida no terminal, nunca fica no código."""

import argparse
import getpass
import sys

from auth import PERFIS_VALIDOS, criar_usuario


def main() -> int:
    parser = argparse.ArgumentParser(description="Cadastra um usuário da API.")
    parser.add_argument("usuario")
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--perfil", default="operador", choices=sorted(PERFIS_VALIDOS))
    args = parser.parse_args()

    senha = getpass.getpass("Senha: ")
    if senha != getpass.getpass("Confirme a senha: "):
        print("As senhas não conferem.")
        return 1

    try:
        criar_usuario(args.usuario, senha, args.tenant, args.perfil)
    except ValueError as exc:
        print(f"Erro: {exc}")
        return 1

    print(f"Usuário '{args.usuario}' criado no tenant '{args.tenant}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
