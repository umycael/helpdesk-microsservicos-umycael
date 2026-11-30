from pathlib import Path
from secrets import token_urlsafe

raiz = Path(__file__).resolve().parent
destino = raiz / ".env"
try:
    with destino.open("x") as arquivo:
        destino.chmod(0o600)
        exemplo = (raiz / ".env.example").read_text()
        arquivo.write(exemplo.replace("JWT_SEGREDO=\n", f"JWT_SEGREDO={token_urlsafe(48)}\n"))
except FileExistsError:
    print(".env já existe.")
else:
    print(".env criado.")
