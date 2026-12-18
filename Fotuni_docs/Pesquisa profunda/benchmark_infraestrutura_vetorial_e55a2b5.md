# Auditoria e benchmark controlado de infraestrutura vetorial

- **Data:** 2026-12-14
- **Base auditada:** snapshot local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não publicado no GitHub.
- **Escopo:** leitura da implementação existente e experimento local com vetores sintéticos. Busca facial e busca visual global permanecem separadas.
- **Publicação:** relatório e scripts na branch `experimental/aud02-vetorial-e55a2b5-public`, commit inicial `d3dc6413daac5063ad7ba4c00bf6aab7acd65552`, criada a partir da `main` pública em `1e2adc19de7d9dfbab44247e333e8c00039d7c86`. O snapshot de código auditado não foi incluído nesta branch.

## Resumo

O código atual não usa banco vetorial. Guarda embeddings faciais e globais em arquivos NPY, metadados CSV e calcula cosseno exato em memória. A pesquisa anterior recomendava exata no MVP e sugeria migrar em escalas de centenas de milhares de vetores, mas não traz um benchmark de banco comparável que sustente esses limites.

Foi executado um benchmark sintético com 10.000 vetores em cada uma das dimensões representativas, 96 consultas, top-10 e 16 escopos independentes (4 clientes × 4 eventos). Em cada consulta, tanto a referência quanto os índices ANN pesquisaram somente o escopo autorizado. HNSW e IVFFlat vieram do FAISS; Qdrant foi avaliado no modo local embutido. Não houve imagens, embeddings reais, pesos de modelos ou dados externos.

Na amostra local, HNSW atingiu recall@10 de 99,48% em dimensão 512 e 98,65% em 2048, com latência p50 de 0,13 ms e 0,56 ms. IVFFlat foi mais rápido (p50 0,04 ms e 0,38 ms), mas recall@10 ficou em 69,90% e 66,46% com `nprobe=8`. Busca exata scoped obteve recall 100%, p50 1,00 ms e 3,27 ms. Qdrant local obteve recall 100%, p50 220 ms/382 ms e RSS do processo 157/385 MiB. São números de bibliotecas e runtimes locais; não sustentam escolha de banco nem extrapolação para produção.

## Auditoria observada no código

| Evidência | Observação |
|---|---|
| `scripts/retrieval/domain/similarity.py:6-21` | Converte para float32, aplica normalização L2 e calcula `E @ q`; não há índice ANN. |
| `scripts/retrieval/application/search.py:9-57` | Face: calcula score de todo vetor, aplica exclusões/limiar, ordena e agrega um resultado por `image_id` (melhor face). |
| `scripts/retrieval/application/search.py:60-91` | Global: score de todos os vetores, exclusões, ordenação e top-k. |
| `scripts/retrieval/adapters/index_store.py:9-30` | Carrega matrizes `.npy` e CSV com `np.load`/`pandas.read_csv`, valida contagem de linhas; não valida dimensões, versão ou checksum do par. |
| `scripts/retrieval/adapters/search_gateway.py:14-53` | Liga exclusões por caminho/hash aos casos de uso; não recebe escopo tenant/evento nem controle de autorização. |
| `scripts/app/runtime.py:55-74,115-130` | Cacheia índices por revisão de tamanho/mtime e escolhe o índice independente da modalidade. |
| `Fotuni_docs/arquitetura_software.md:3-18,34-40` | Documenta monólito modular local, adaptadores, vetores em arquivos e índices independentes por álbum. |
| `Fotuni_docs/dados_modelos_privacidade.md:5-19` | Registra que descritores faciais são vinculáveis a pessoas, não versionar índices/pesos privados, e restrições de licença histórica dos modelos. |
| `tests/test_retrieval_methodology.py:136-166,224-280` | Testa métricas, normalização/ordem de vetores, exclusão da imagem fonte e manifesto; não testa banco vetorial, ANN, latência, RAM, multi-tenant ou recuperação de backup. |
| `requirements/README.md:1-15` | Ambiente fixado é Python 3.10/Windows e instalação de referência CUDA. Não declara cliente de banco vetorial como dependência atual. |

Resultado de auditoria: matrizes NPY/CSV são persistência em arquivo; não constituem banco vetorial. As buscas facial/global compartilham domínio de similaridade e ranking, mas mantêm seus próprios vetores, rotinas de indexação e recuperações. Não há hoje isolamento de tenant/evento no caminho do ranking observado.

## Histórico documental e limites

`Fotuni_docs/Pesquisa profunda/bancos de dados vetoriais,.md:7-20,40-60,143-162,265-297` recomenda pgvector ou Qdrant como candidatos, exata no MVP, ANN quando latência/volume justificarem, e sugere cargas sintéticas. O documento também inclui estimativas de custo, throughput e limites como “100–300k” ou “>500k”, e afirma medições de inferência em GPU. Não foram encontrados dados brutos, comandos, hardware comparável ou protocolo reprodutível para latência/limite de troca da busca vetorial; portanto, esses números são histórico/documentação, não resultados deste benchmark nem evidência que confirme o limiar.

## Benchmark reproduzível

### Hipótese e referência

- Hipótese: ANN pode reduzir a latência de consulta em relação ao scan exato mantendo recall@10 acordado; filtros de cliente/evento precisam ser aplicados no próprio caminho de busca.
- Baseline: produto interno de vetores float32 L2-normalizados via NumPy, sobre o conjunto do tenant/evento da consulta. Para esses vetores, produto interno equivale à similaridade de cosseno.
- Candidatos medidos: FAISS `IndexHNSWFlat` (`M=24`, `efConstruction=100`, `efSearch=64`); FAISS `IndexIVFFlat` (`nlist=15` para este cenário e `nprobe=8`; a fórmula do script é `min(32, max(1, tamanho_da_partição // 40))`, com 625 vetores por partição); Qdrant Client local embutido com payload `tenant_id` e `event_id` e filtro obrigatório na consulta.
- Datasets: gerados uniformemente com NumPy `default_rng`; seed de entrada 20261214. O JSON histórico do Qdrant registrou `seed=20261215`, valor que correspondia à seed efetiva usada pelo gerador. O script publicado torna essa distinção explícita: recebe `--seed 20261214` e grava `input_seed=20261214` e `effective_seed=20261215`, pois usa `args.seed + 1`. Os demais scripts usam a seed de entrada diretamente. Foram 10.000 vetores por dimensão (512 e 2048), 96 consultas por dimensão, quatro tenants e quatro eventos por tenant; `k=10`. Cada partição contém aproximadamente 625 itens.
- Dados/pesos: sintéticos, sem origem ou licença de dataset/modelo externo. Nenhum arquivo vetorial bruto é versionado.
- Máquina: HP Victus 15-fa0xxx, Intel Core i7-12650H (10 cores/16 threads), Windows 11 Home, 24 GiB RAM visível. Execução com FAISS e BLAS limitados a 1 thread.
- Ambiente experimental fora do checkout: Python 3.10.20, NumPy 2.2.6, FAISS CPU 1.12.0 (AVX2), Qdrant Client 1.15.1 e psutil 7.1.0 (medição de RSS). Para Milvus Lite foram usados PyMilvus 3.0.4 e Milvus Lite 3.2.2. O runtime compartilhado do projeto não foi alterado.
- Qdrant/Milvus executados com NumPy/BLAS/OMP limitados a 1 thread. Milvus Lite isolado: PyMilvus 3.0.4 + Milvus Lite 3.2.2; a instalação de `milvus-lite` foi explícita, pois o extra do PyMilvus não foi aplicado pelo pip Windows.
- Preparação e comandos (PowerShell, a partir da raiz do worktree local que contém o snapshot `e55a2b5771200d629e94bc37dfcca8ba7b56905f`; a branch pública não contém esse código):

```powershell
$fotuniVectorVenv = Join-Path $env:TEMP 'fotuni-vector-e55a2b5-venv'
$fotuniVectorResults = Join-Path $env:TEMP 'fotuni-vector-e55a2b5-results'
if (-not (Test-Path (Join-Path $fotuniVectorVenv 'Scripts/python.exe'))) { py -3.10 -m venv $fotuniVectorVenv }
$fotuniVectorPython = Join-Path $fotuniVectorVenv 'Scripts/python.exe'
& $fotuniVectorPython -m pip install "numpy==2.2.6" "faiss-cpu==1.12.0" "qdrant-client==1.15.1" "psutil==7.1.0" "pymilvus==3.0.4" "milvus-lite==3.2.2"
New-Item -ItemType Directory -Path $fotuniVectorResults -Force | Out-Null
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
& $fotuniVectorPython scripts\experiments\vector_benchmark_synthetic.py --output $fotuniVectorResults --seed 20261214 --n 10000 --queries 96 --k 10 --threads 1
& $fotuniVectorPython scripts\experiments\qdrant_local_synthetic.py --output $fotuniVectorResults --seed 20261214 --n 10000 --queries 96 --k 10
& $fotuniVectorPython scripts\experiments\milvus_lite_synthetic.py --output $fotuniVectorResults --seed 20261216 --n 10000 --queries 96 --k 10
```

### Resultados medidos

| Dimensão | Método | Recall@10 | p50 ms | p95 ms | p99 ms | QPS serial aproximado | Construção / ingestão ms | Fugas de escopo |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 512 | NumPy exata, escopo | 1,0000 | 1,001 | 1,787 | 2,349 | 934 | — | 0 |
| 512 | FAISS HNSW | 0,9948 | 0,133 | 0,328 | 0,457 | 6.529 | 718 | 0 |
| 512 | FAISS IVFFlat | 0,6990 | 0,042 | 0,085 | 0,135 | 20.243 | 94 | 0 |
| 2048 | NumPy exata, escopo | 1,0000 | 3,269 | 5,297 | 5,736 | 300 | — | 0 |
| 2048 | FAISS HNSW | 0,9865 | 0,559 | 1,908 | 2,653 | 1.208 | 2.266 | 0 |
| 2048 | FAISS IVFFlat | 0,6646 | 0,385 | 1,281 | 1,751 | 1.833 | 529 | 0 |
| 512 | Qdrant local em memória | 1,0000 | 220,222 | 292,712 | 334,694 | 4,6 | 4.556 ingestão | 0 |
| 2048 | Qdrant local em memória | 1,0000 | 381,665 | 532,621 | 568,947 | 2,6 | 20.235 ingestão | 0 |

Os resultados brutos completos (`metrics.csv`, `run.json`, `qdrant_local.json`) estão em `$fotuniVectorResults`, fora do repositório. O RSS foi medido no script Qdrant após carga; os vetores brutos ocupam teoricamente 19,5 MiB (512) e 78,1 MiB (2048), sem overhead de Python, payload, allocator ou índice. Não se mediu pico de RSS do processo para FAISS.

### Comparação de bancos e alternativas

| Opção | Viabilidade nesta execução | Evidência/resultados | Leitura técnica |
|---|---|---|---|
| PostgreSQL + pgvector | Não executado. Sem `psql`/servidor PostgreSQL observado e Docker Engine indisponível. Cliente Python isolado não substitui o servidor/extensão. | Nenhum resultado de latência ou recall. | Melhor candidato quando dados relacionais/ACID, joins e governança PostgreSQL dominarem. Compare scan exato, HNSW e IVFFlat no mesmo servidor; avaliar filtros SQL seletivos porque ANN pode retornar menos de k. |
| Qdrant | Modo local embutido executado com vetor + filtros por tenant/evento. Não é serviço Qdrant nem distribuição/cluster. | Métricas registradas em `qdrant_local.json`; recall 1,0 e escopo sem fugas, mas p50 alto. O modo local não configura/mede servidor HNSW/disco. | Próximo candidato se filtros vetoriais e operação dedicada forem necessários. O teste de hoje valida API e escopo básico, não HA, persistência, RAM de servidor ou ANN de produção. |
| Milvus | PyMilvus 3.0.4 e Milvus Lite 3.2.2 instalados em venv isolado; arquivo local foi aberto no Windows. O script declarou índice HNSW e escopo escalar, mas a carga de 10k/96 consultas não terminou em tempo razoável. O processo atingiu ~1,3 GiB RSS e emitiu gRPC `GOAWAY ENHANCE_YOUR_CALM / too_many_pings`; interrompi o processo de pesquisa isolado. | Não há métricas válidas de busca Milvus. Arquivos locais parciais ficaram somente no diretório temporário externo. | Lite confirma disponibilidade do runtime, mas o comportamento observado sinaliza custo alto no harness/ambiente. Investigar limites do Windows/runtime e repetir com lote reduzido antes de comparar; não interpretar falha como comparação de produto ou ANN. Lite não valida cluster/alta disponibilidade. |
| FAISS HNSW / IVF | Executado como biblioteca local, sem serviço/persistência transacional. | Tabela acima. | Útil para isolar custo/qualidade do algoritmo ANN. Não resolve payload filters, multi-tenant, ACL, durabilidade nem atualizações de negócio. |

Fontes oficiais consultadas em 2026-12-14: [pgvector: busca exata/ANN, índices e filtros](https://github.com/pgvector/pgvector), [Qdrant: multitenancy](https://qdrant.tech/documentation/manage-data/multitenancy/), [Qdrant: modo local do cliente Python](https://qdrant.tech/documentation/quickstart/), [Milvus: opções de implantação](https://milvus.io/docs/install-overview.md), [Milvus Lite local](https://milvus.io/docs/milvus_lite.md), [Milvus: nota operacional sobre Windows](https://milvus.io/docs/operational_faq.md).

Limite de fonte: o CodeGraph não tem índice neste worktree (`.codegraph` ausente), e não foi reindexado; a auditoria foi feita por leitura local. Google Drive/Biblioteca não foram consultados nesta execução; a documentação de pesquisa vetorial disponível no checkout foi examinada.

## Interpretação, limites e critérios

1. HNSW foi o candidato ANN mais forte nesta configuração, com recall acima de 98%, mas a diferença de tamanho/latência está restrita a 625 vetores por escopo e 96 consultas aleatórias. A configuração não foi calibrada.
2. IVF mostrou claramente a troca entre latência e recall no `nprobe=8`; precisa varrer `nprobe`/`nlist`, repetir seeds e ajustar critério mínimo de recall antes de qualquer recomendação.
3. A comparação FAISS mede somente algoritmo. Os valores do Qdrant local estão apresentados na tabela de resultados e devem ser lidos como modo local embutido, não como benchmark de servidor.
4. Nenhum valor prova que “exata deixa de servir em 100k/500k”. Próxima grade deve incluir 10k, 100k e 1M (se RAM permitir), mais dimensões 512/2048, pelo menos 5 seeds, aquecimento, consultas distribuídas por escopo, concorrência 1/4/16, inserções/deletes e RSS/pico e tamanho persistido.
5. Critério sugerido para experimentar, ainda não aprovado como aceitação de produto: recall@10 ≥0,98 em cada modalidade e escopo; p95/p99 definidos a partir do SLA do produto; zero fuga tenant/evento em testes negativos de autorização; demonstrar exclusão/atualização e restauração. Medir separadamente busca facial e global com seus próprios vetores e relevância.
6. A filtragem no cliente não é fronteira de segurança. O backend deve derivar tenant/evento da sessão autorizada e construir o filtro sempre; a consulta sem escopo deve falhar fechada. Testes devem tentar remover/alterar o filtro, acessar ID de outra partição e validar resultado vazio após exclusão.

## Recomendação e próximos passos

- Manter NPY/CSV + busca exata como baseline funcional e científica no estágio atual; não há evidência para migrar ainda.
- Fazer uma comparação controlada de serviços completos em Linux ou runtime dedicado: PostgreSQL atual + pgvector, Qdrant server e Milvus Standalone, todos no mesmo host/recurso e mesma carga; comparar ANN com exata e filtros equivalentes.
- Executar primeiro uma grade menor que caiba localmente e medir RAM e armazenamento de índice; avançar para 100k/1M após medir custo de memória e evitar extrapolação. Separar payload/index tenant/evento e fazer medição de filtros seletivos e dense.
- Para arquitetura, manter datasets/índices independentes facial e global, tenant/evento como chaves de escopo obrigatórias, metadados relacionais como autoridade e embeddings associados a IDs opacos. Definir retenção/exclusão, backup e autorização antes de qualquer dado facial real. Não adotar Kafka, microsserviços ou Kubernetes até que benchmark operacional justifique.
- Reavaliar licenças por separado: licença do código do banco/biblioteca (pgvector/PostgreSQL, Qdrant, Milvus/FAISS) não concede licença dos modelos/pesos/datasets faciais. Este ensaio usou dados sintéticos e pesos zero, logo sua elegibilidade de pesquisa/comercial é separada e não altera as condições InsightFace/`buffalo_l` registradas em `dados_modelos_privacidade.md`.

## Execuções, alterações e pendências

- Executado: inspeção do código e documentação; criação do ambiente venv externo; FAISS sintético exato/HNSW/IVF; Qdrant local com filtros sintéticos; smoke de Milvus Lite e tentativa de carga interrompida após consumo de ~1,3 GiB e sinal de transporte `GOAWAY`; verificação do Docker (daemon não encontrado); consulta de hardware.
- Não executado/concluído: testes unitários do Fotuni (não repetidos; os 29 testes da baseline estavam registrados como aprovados); PostgreSQL/pgvector; Qdrant server; métricas Milvus válidas ou Milvus Standalone/distribuído; benchmark de pico de RAM FAISS, concorrência, persistência, backup/restore ou cargas maiores.
- Arquivos de pesquisa novos no worktree: `scripts/experiments/vector_benchmark_synthetic.py`, `scripts/experiments/qdrant_local_synthetic.py`, `scripts/experiments/milvus_lite_synthetic.py` e este relatório. Dados, ambiente e resultados brutos são externos ao checkout.
- Durante o ensaio original não houve commit, push, merge ou deploy, nem mudança de código de produção, dados pessoais, pesos ou índices existentes. Os três scripts e este relatório foram posteriormente publicados na branch `experimental/aud02-vetorial-e55a2b5-public`, cujo commit inicial é `d3dc6413daac5063ad7ba4c00bf6aab7acd65552`. A publicação parte da `main` em `1e2adc19de7d9dfbab44247e333e8c00039d7c86` e não inclui o snapshot local de código `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, os dados brutos, pesos ou índices.
