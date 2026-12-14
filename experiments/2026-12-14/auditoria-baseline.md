# Auditoria do baseline do Fotuni

Data da execução: 2026-12-14. A revisão de código e os testes usaram o commit `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, na branch experimental `experimental/baseline-e55a2b5`. O GitHub confirmou que os nomes `Artur-Duarte17/Projeto_de_Pesquisa` e `Artur-Duarte17/Fotuni` resolvem para o mesmo repositório, cujo nome atual é Fotuni. A referência remota `main` consultada durante a auditoria era `1e2adc19de7d9dfbab44247e333e8c00039d7c86`.

## Implementação observada

| Frente | Baseline observado | Evidência |
| --- | --- | --- |
| Facial | O adaptador inicia InsightFace com `buffalo_l`. A aplicação pontua os vetores por cosseno, aplica o limiar quando configurado e retém o rosto de maior pontuação por foto. | [Adaptador facial](../../scripts/retrieval/adapters/face_model.py#L20), [ranking facial](../../scripts/retrieval/application/search.py#L9), [adaptador de consulta](../../scripts/retrieval/adapters/search_gateway.py#L14) |
| Visual global | ResNet50 com pesos padrão do torchvision, camada classificadora removida e vetor normalizado. O ranking global pontua e ordena os descritores das fotos. | [Extração global](../../scripts/retrieval/adapters/global_model.py#L38), [ranking global](../../scripts/retrieval/application/search.py#L60), [independência no aplicativo](../../scripts/app/runtime.py#L126) |
| Vetorial | Cada modalidade tem uma matriz NPY e metadados CSV. O cálculo exato usa normalização L2 e produto entre matriz e consulta. | [Leitura dos índices](../../scripts/retrieval/adapters/index_store.py#L9), [similaridade](../../scripts/retrieval/domain/similarity.py#L6), [métricas](../../scripts/retrieval/domain/metrics.py#L8) |

A aplicação auditada é o laboratório local em Streamlit. A API, a galeria multiusuário e o isolamento por conta e evento fazem parte da arquitetura candidata do produto. A validação da aplicação local mede um escopo diferente da avaliação de relevância e da avaliação da arquitetura multiusuário. [Arquitetura do laboratório](../../Fotuni_docs/arquitetura_software.md) · [Arquitetura candidata do produto](../../Fotuni_docs/produto/02-elaboracao/02-projeto-tecnico/arquitetura.md)

## Evidência histórica

O histórico registra mAP facial de 0,952261 no protocolo Gallagher com 20 consultas selecionadas. Duas consultas partiram da mesma foto. A seleção dependia da frequência e da preparação válida da face. A auditoria atual não reproduziu esse protocolo. O documento também descreve o recorte central de 224 × 224 da configuração global e propõe isolar experimentalmente seu efeito. [Evolução e pendências, seções 1 e 2](../../Fotuni_docs/EVOLUCAO_E_PENDENCIAS.md#L65)

Os relatórios de pesquisa profunda foram localizados em [Fotuni_docs/Pesquisa profunda](../../Fotuni_docs/Pesquisa%20profunda). São referências para selecionar os candidatos. O critério de evidência adotado segue a Biblioteca de Software, `AGENTS.md`, seção “Evidência e confiança”, que pede confrontar a referência histórica com o código atual e explicitar o alcance de cada verificação.

## Reexecução e resultados

Execute no worktree da branch experimental com o interpretador do ambiente de referência. A variável `$fotuniPython` deve apontar para `laboratorio/cibir_gpu/Scripts/python.exe` no checkout onde esse ambiente está disponível.

```powershell
& $fotuniPython -B scripts/validate_environment.py --require-cuda --output (Join-Path ([System.IO.Path]::GetTempPath()) 'fotuni-env.json')
& $fotuniPython -B -m pytest -q -p no:cacheprovider
```

| Verificação | Resultado |
| --- | --- |
| Validação de ambiente EX-007 | Aprovada. PyTorch executou a multiplicação em CUDA; ONNX Runtime executou o ensaio de soma com `CUDAExecutionProvider`. |
| Suíte completa | 111 testes e 73 subtestes aprovados em 16,87 s. |
| Verificação anterior de Engenharia | 29 testes e 55 subtestes aprovados em 8,86 s no subconjunto de metodologia, arquitetura e proveniência. Esse resultado está contido no escopo da suíte completa. |

Hardware e runtime: Windows, Python 3.10.20, NVIDIA GeForce RTX 3050 Ti Laptop GPU, 4 GiB de VRAM, driver 621.47, PyTorch 2.11.0+cu128, torchvision 0.26.0+cu128, ONNX Runtime GPU 1.23.2 e NumPy 2.2.6. A Engenharia adicionou pytest ao ambiente de referência após recuperar o pip com ensurepip. Houve aviso sobre metadados preexistentes de gdown 5.2.0.

A suíte usa arquivos temporários e substitutos de serviços quando aplicável. Esta verificação não mediu acurácia em fotografias reais, comparação de modelos nem desempenho de banco vetorial. O Docker Engine não estava acessível na checagem inicial. Os experimentos de cada modalidade têm protocolos e resultados próprios.
