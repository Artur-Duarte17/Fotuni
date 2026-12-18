# Comece por aqui

O Fotuni é uma aplicação local de recuperação de fotografias por pessoa e semelhança visual.

## Para executar

1. Leia o [README](README.md).
2. Confira os requisitos e o procedimento de instalação em [requirements/README.md](requirements/README.md).
3. Configure o ambiente Python compatível.
4. Na raiz do repositório, execute:

```powershell
& .\.venv\Scripts\python.exe -m streamlit run scripts\app\streamlit_app.py --server.address 127.0.0.1
```

5. Acesse **http://127.0.0.1:8501**.
6. Em **Meus álbuns**, cadastre uma pasta local de fotografias e prepare os índices.
7. Em **Buscar fotos**, escolha o álbum, defina o tipo de busca e envie uma imagem de referência.

Para encerrar, pressione `Ctrl+C` no terminal.

## Antes de usar dados reais

- Utilize apenas fotografias com autorização adequada.
- Não inclua fotografias de crianças em demonstrações ou documentos públicos.
- Mantenha fotografias, recortes faciais, descritores e índices fora do Git.
- Leia [dados, modelos e privacidade](docs/dados_modelos_privacidade.md).

A aplicação não faz backup das fotografias originais. Os índices não substituem os arquivos de origem.
