# Documentação da aplicação

## Produto Fotuni

O [índice da documentação por marcos](produto/README.md) apresenta o estado do produto, os rascunhos e as condições para avançar.

## Aplicação local de pesquisa

- [Como executar e usar](../README.md).
- [Arquitetura e responsabilidades](arquitetura_software.md).
- [Fotografias, modelos e dados locais](dados_modelos_privacidade.md).
- [Organização da aplicação e dos materiais de pesquisa](organizacao_aplicacao_20261021.md).
- [Ambiente e dependências](../requirements/README.md).

Os originais precisam continuar disponíveis na origem. Índices externos de pastas locais apontam para fotografias no computador. Em álbuns do Drive, as prévias e os downloads exigem acesso ao link original.

## Verificação funcional com fotografias reais

`scripts/validate_app_acceptance.py` executa preparação, buscas, paginação, atualização e remoção de um álbum exclusivo de teste.

Para consultar os parâmetros:

```powershell
& .\.venv\Scripts\python.exe scripts\validate_app_acceptance.py --help
```

Use uma pasta externa de teste com mais de 50 fotografias, uma referência com várias pessoas e os formatos que deseja verificar. Informe a pasta em `--photo-dir`, um destino novo em `--run-root` e um nome exclusivo em `--album-name`.

O teste integrado fornece o upload programaticamente; os modelos e as buscas são reais. A amostra de aceitação anterior não cobre JPEG acima do limite normal do decodificador. Quando essa condição não for testada, registre explicitamente a opção `--skip-oversized-jpeg`.

Os testes funcionais verificam o comportamento da aplicação e não medem acurácia ou validade científica dos resultados.
