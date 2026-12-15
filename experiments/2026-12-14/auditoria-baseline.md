# Auditoria do baseline do Fotuni

Data da auditoria original: 2026-12-14. O código e os testes foram inspecionados no snapshot local de pesquisa `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, que não foi publicado no GitHub. Este relatório foi publicado na branch `experimental/aud02-baseline-e55a2b5-public`; seu commit inicial de publicação é `f547bb02ab3c8a131361349f7f119ae8c353727e`. A branch pública foi criada a partir da `main` em `1e2adc19de7d9dfbab44247e333e8c00039d7c86` e acrescenta somente os dois relatórios Markdown desta entrega. O repositório público é `Artur-Duarte17/Fotuni`.

**Limite de proveniência:** os caminhos de arquivos e números de linha deste relatório referem-se ao snapshot local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não ao código herdado da `main` pública. Embora alguns caminhos também existam na base pública, eles não são apresentados como cópia do código auditado. O snapshot de código, os documentos de apoio locais e os logs integrais não fazem parte desta publicação.

## Implementação observada

| Frente | Baseline observado | Evidência |
| --- | --- | --- |
| Facial | O adaptador inicia InsightFace com `buffalo_l`. A aplicação pontua os vetores por cosseno, aplica o limiar quando configurado e retém o rosto de maior pontuação por foto. | Snapshot local: `scripts/retrieval/adapters/face_model.py:20`, `scripts/retrieval/application/search.py:9`, `scripts/retrieval/adapters/search_gateway.py:14`. |
| Visual global | ResNet50 com pesos padrão do torchvision, camada classificadora removida e vetor normalizado. O ranking global pontua e ordena os descritores das fotos. | Snapshot local: `scripts/retrieval/adapters/global_model.py:38`, `scripts/retrieval/application/search.py:60`, `scripts/app/runtime.py:126`. |
| Vetorial | Cada modalidade tem uma matriz NPY e metadados CSV. O cálculo exato usa normalização L2 e produto entre matriz e consulta. | Snapshot local: `scripts/retrieval/adapters/index_store.py:9`, `scripts/retrieval/domain/similarity.py:6`, `scripts/retrieval/domain/metrics.py:8`. |

A aplicação auditada é o laboratório local em Streamlit. A API, a galeria multiusuário e o isolamento por conta e evento fazem parte da arquitetura candidata do produto. A validação da aplicação local mede um escopo diferente da avaliação de relevância e da avaliação da arquitetura multiusuário. As referências documentais consultadas foram `Fotuni_docs/arquitetura_software.md` e `Fotuni_docs/produto/02-elaboracao/02-projeto-tecnico/arquitetura.md`; ambas pertencem ao checkout local usado na auditoria e não estão incluídas nesta branch pública.

## Evidência histórica

O histórico registra mAP facial de 0,952261 no protocolo Gallagher com 20 consultas selecionadas. Duas consultas partiram da mesma foto. A seleção dependia da frequência e da preparação válida da face. A auditoria atual não reproduziu esse protocolo. O documento também descreve o recorte central de 224 × 224 da configuração global e propõe isolar experimentalmente seu efeito. A referência foi `Fotuni_docs/EVOLUCAO_E_PENDENCIAS.md`, seções 1 e 2, disponível no checkout local e não publicada nesta branch.

Os relatórios de pesquisa profunda foram localizados em `Fotuni_docs/Pesquisa profunda/` no checkout local. São referências para selecionar os candidatos, mas não estão incluídos nesta branch pública. O critério de evidência adotado segue a Biblioteca de Software, `AGENTS.md`, seção “Evidência e confiança”; esse arquivo também pertence às fontes locais consultadas e não foi publicado nesta entrega.

## Reexecução e resultados

Os comandos abaixo só reproduzem a verificação no checkout local que contém o snapshot `e55a2b5771200d629e94bc37dfcca8ba7b56905f` e o ambiente de referência já preparado. A branch pública deste relatório não contém esse snapshot nem o ambiente. Execute a partir da raiz do checkout local correto:

```powershell
$fotuniCheckout = (Get-Location).Path
$fotuniSourceCommit = (& git -C $fotuniCheckout rev-parse HEAD).Trim()
if ($fotuniSourceCommit -ne 'e55a2b5771200d629e94bc37dfcca8ba7b56905f') { throw 'Checkout incorreto: use o snapshot local e55a2b5.' }
$fotuniPython = Join-Path $fotuniCheckout 'laboratorio/cibir_gpu/Scripts/python.exe'
if (-not (Test-Path $fotuniPython)) { throw 'Interpretador do ambiente de referência não encontrado.' }
& $fotuniPython -B scripts/validate_environment.py --require-cuda --output (Join-Path ([System.IO.Path]::GetTempPath()) 'fotuni-env.json')
& $fotuniPython -B -m pytest -q -p no:cacheprovider
```

| Verificação | Resultado |
| --- | --- |
| Validação de ambiente EX-007 | Aprovada. PyTorch executou a multiplicação em CUDA; ONNX Runtime executou o ensaio de soma com `CUDAExecutionProvider`. |
| Suíte completa | 111 testes e 73 subtestes aprovados em 16,87 s. |
| Verificação anterior de Engenharia | 29 testes e 55 subtestes aprovados em 8,86 s no subconjunto de metodologia, arquitetura e proveniência. Esse resultado está contido no escopo da suíte completa. |
| Validação separada da base pública | Reexecução no snapshot público `1e2adc19de7d9dfbab44247e333e8c00039d7c86`: 101 testes e 71 subtestes aprovados em 18,43 s. |

A execução de 111 testes/73 subtestes e a validação CUDA EX-007 referem-se exclusivamente ao snapshot local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`. A saída integral do pytest e o JSON de EX-007 foram preservados nos artefatos locais de pesquisa, fora do Git; esta publicação contém o resumo, não os arquivos brutos. A validação separada de 101 testes/71 subtestes corresponde à base pública `1e2adc19de7d9dfbab44247e333e8c00039d7c86`; os dois resultados não devem ser somados nem tratados como uma única execução.

Hardware e runtime: Windows, Python 3.10.20, NVIDIA GeForce RTX 3050 Ti Laptop GPU, 4 GiB de VRAM, driver 621.47, PyTorch 2.11.0+cu128, torchvision 0.26.0+cu128, ONNX Runtime GPU 1.23.2 e NumPy 2.2.6. A Engenharia adicionou pytest ao ambiente de referência após recuperar o pip com ensurepip. Houve aviso sobre metadados preexistentes de gdown 5.2.0.

A suíte usa arquivos temporários e substitutos de serviços quando aplicável. Esta verificação não mediu acurácia em fotografias reais, comparação de modelos nem desempenho de banco vetorial. O Docker Engine não estava acessível na checagem inicial. Os experimentos de cada modalidade têm protocolos e resultados próprios.

### Reprodução da suíte da base pública

Em um checkout do repositório público Fotuni fixado no commit `1e2adc19de7d9dfbab44247e333e8c00039d7c86`, execute da raiz, com o interpretador do ambiente de referência Windows/Python 3.10:

```powershell
git rev-parse HEAD
& $fotuniPython -B -m pytest -q -p no:cacheprovider
```

Saída da reexecução: `101 passed, 71 subtests passed in 18.43s`. Esse comando não executa a validação CUDA.
