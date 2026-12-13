# Documentação da aplicação

- [Como executar e usar](../README.md).
- [Arquitetura e responsabilidades](arquitetura_software.md).
- [Fotografias, modelos e dados locais](dados_modelos_privacidade.md).
- [Organização da aplicação e dos materiais de pesquisa](organizacao_aplicacao_20261021.md).
- [Ambiente e dependências](../requirements/README.md).

Índices externos devem apontar para fotografias que continuem disponíveis no computador. Os índices não substituem nem armazenam cópias de segurança dos arquivos originais.

## Verificação funcional com fotografias reais

`scripts/validate_app_acceptance.py` executa preparação, buscas, paginação, atualização e remoção de um álbum exclusivo de teste.

Para consultar os parâmetros:

```powershell
& .\.venv\Scripts\python.exe scripts\validate_app_acceptance.py --help
```

Use uma pasta externa de teste com mais de 50 fotografias, uma referência com várias pessoas e os formatos que deseja verificar. Informe a pasta em `--photo-dir`, um destino novo em `--run-root` e um nome exclusivo em `--album-name`.

O teste integrado fornece o upload programaticamente; os modelos e as buscas são reais. A amostra de aceitação anterior não cobre JPEG acima do limite normal do decodificador. Quando essa condição não for testada, registre explicitamente a opção `--skip-oversized-jpeg`.

Os testes funcionais verificam o comportamento da aplicação e não medem acurácia ou validade científica dos resultados.
