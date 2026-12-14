# Fotuni — relatório consolidado da etapa experimental

Snapshot histórico de 14/12/2026 no commit `e55a2b5771200d629e94bc37dfcca8ba7b56905f`. Este relatório registra o estado daquele fechamento e não substitui a revisão atual de publicação. O [relatório do baseline](auditoria-baseline.md) registra a auditoria de implementação, o ambiente, os comandos e a aprovação de 111 testes e 73 subtestes. A verificação CUDA passou com PyTorch e ONNX Runtime. As três frentes executaram em branches de pesquisa independentes.

## Busca facial

A busca atual usa InsightFace com `buffalo_l`, SCRFD, alinhamento por pontos faciais e ArcFace. A consulta ordena por cosseno e retém o melhor rosto por foto. A auditoria não encontrou agrupamento de identidades integrado ao aplicativo. O mAP de 0,952261 no Gallagher é um resultado histórico de 20 consultas selecionadas.

| Ensaio | Resultado medido |
| --- | --- |
| Ranking com vetores gerados | AP 0,5556, P@5 0,40 e R@3 0,6667. O caso verificou agregação antes do corte e uma foto relevante ausente do índice. |
| Limiar com vetores gerados | Em teste separado da calibração, o limiar 0,660 retornou 336/336 matches verdadeiros e 0/4.224 falsos. Com 0,35 foram 96/4.224 falsos. Essa geometria simulada favorece a separação entre classes. |
| Agrupamento com vetores gerados | Componentes conectados, ligação completa e HDBSCAN atingiram precisão de pares de 1,000 e recall de 0,952, 0,429 e 0,429. Um contraexemplo separado produziu quatro pares falsos por transitividade dos componentes conectados. |
| Face Synthetics, pesquisa não comercial | Com o conteúdo reduzido a 64 px, SCRFD acertou 91/100 e YuNet 80/100 pelo critério de ponto médio. O p95 em CPU foi 614,1 ms e 66,3 ms, respectivamente, com resoluções e runtimes diferentes. A amostra não sustenta estimativa de AP por IoU ou de falsos positivos. |
| DigiFace-1M, pesquisa não comercial | Com 12 identidades de calibração e 12 de teste, ArcFace e SFace obtiveram mAP integral de 1,0000 e 0,9826 e mAP após limiar de 1,0000 e 0,8438. O teste mediu TAR de 72/72 e 61/72, e FMR de 5/792 e 4/792. |

Os três testes específicos do piloto passaram também na reexecução de verificação. A R-UDA restringe o uso dos dados e dos resultados dos dois pilotos da Microsoft a pesquisa não comercial. Os pesos públicos do InsightFace exigem licença comercial separada. Os pilotos documentam o método acadêmico. Uma avaliação para o produto requer insumos e condições de uso próprios. [Face Synthetics](https://github.com/microsoft/FaceSynthetics/blob/main/LICENSE.txt) · [DigiFace-1M](https://github.com/microsoft/DigiFace1M/blob/main/LICENSE) · [InsightFace Model Zoo](https://github.com/deepinsight/insightface/blob/master/python-package/docs/model_zoo.md)

**Artefatos.** Branch `experimental/fotuni-facial-e55a2b5`, relatório e comandos em `experiments/facial/RELATORIO.md`, scripts e testes no mesmo diretório.

## Busca visual global

O extrator atual é ResNet50 ImageNet V2, com um descritor normalizado de 2.048 dimensões por fotografia. Foram executados em CPU dois ensaios pareados com 24 consultas e 72 imagens sintéticas na galeria, cobrindo composição, sequência e quase duplicata.

| Modelo e preparo | Dimensão | mAP | Recall@10 | nDCG@10 |
| --- | ---: | ---: | ---: | ---: |
| ResNet50, preparo padrão com recorte central | 2.048 | 0,8990 | 1,0000 | 0,9505 |
| DINOv2 ViT-S/14, token CLS | 384 | 0,6928 | 0,9028 | 0,8100 |
| CLIP ViT-B/32, codificador de imagem | 512 | 0,6638 | 0,7639 | 0,7489 |

No ensaio de pré-processamento da mesma ResNet50, recorte central, letterbox e redimensionamento direto para 224 × 224 obtiveram mAP de 0,8990, 0,8304 e 0,9838. As formas do conjunto favorecem preservação do enquadramento e controles simples. Os três modelos ficaram acima de 0,93 de AP médio para quase duplicatas. Para a próxima comparação, mantenha imagens e relevância pareadas, divida por evento ou família e reporte também as categorias em que cada candidato perde qualidade. A documentação do DINOv2 descreve licença Apache 2.0 para o código e os pesos de visão usados. O repositório CLIP publica licença MIT e condições de uso no seu model card. [DINOv2](https://github.com/facebookresearch/dinov2#license) · [CLIP](https://github.com/openai/CLIP)

**Artefatos.** Branch `experimental/fotuni-global-e55a2b5`, scripts `scripts/experiments/global_preprocessing_synthetic.py` e `scripts/experiments/global_candidates_synthetic.py`. O relatório está em `scripts/experiments/relatorio-busca-global.md`. As métricas gerais e por categoria foram reproduzidas com os scripts finais. A verificação também corrigiu a URL do checkpoint CLIP no metadado, conferida com o SHA-256 oficial.

## Infraestrutura vetorial

A busca atual mantém NPY/CSV e pontuação exata em memória, com índices distintos por modalidade. Na carga sintética foram 10.000 vetores por dimensão, separados em 16 escopos de cliente/evento. Foram usadas 96 consultas por dimensão, top-10, aproximadamente 625 vetores por escopo e uma thread. As latências abaixo são de implementações locais sob esse protocolo.

| Método | Recall@10 d=512 / d=2.048 | Latência p50 em ms d=512 / d=2.048 |
| --- | --- | --- |
| NumPy exata | 1,0000 / 1,0000 | 1,001 / 3,269 |
| FAISS HNSW | 0,9948 / 0,9865 | 0,133 / 0,559 |
| FAISS IVFFlat, 8 probes | 0,6990 / 0,6646 | 0,042 / 0,385 |
| Qdrant Client local embutido | 1,0000 / 1,0000 | 220,222 / 381,665 |

Nenhuma consulta do ensaio retornou resultado fora do escopo aplicado. Essa verificação cobre a carga sintética do benchmark. A autorização do produto ainda precisa ser validada no servidor. Milvus Lite abriu em Windows, mas o ensaio com HNSW foi interrompido após erro gRPC e não produziu métricas utilizáveis. PostgreSQL/pgvector, Qdrant Server e Milvus Standalone ou distribuído ficaram pendentes. A comparação local mede algoritmos e runtimes distintos; a seleção de banco requer uma carga pareada entre serviços. [pgvector](https://github.com/pgvector/pgvector) · [Qdrant](https://qdrant.tech/documentation/manage-data/indexing/) · [Milvus](https://milvus.io/docs/index-explained.md)

**Artefatos.** Branch `experimental/fotuni-vetorial-e55a2b5`, relatório `Fotuni_docs/Pesquisa profunda/benchmark_infraestrutura_vetorial_e55a2b5.md`, três scripts em `scripts/experiments/`. O relatório inclui p95/p99, uso de RAM onde medido, configurações e falhas.

## Arquitetura e próximos experimentos

1. **Baseline do laboratório.** Preservar a busca exata e as modalidades independentes. Identificar cada índice por modalidade, versão de modelo e dimensão. Validar a correspondência do manifesto com os metadados antes de carregar. Usar o ranking exato como referência matemática para ANN.
2. **Limites do produto.** Manter a proposta documentada de API modular, worker de processamento e armazenamento de objetos. A autorização do servidor deve derivar conta e evento da sessão e aplicar o escopo a toda consulta vetorial. Metadados e exclusões pertencem ao domínio de mídia. Versões de índice, embeddings e filtros permanecem próprios de cada modalidade.
3. **Qualidade facial.** Preparar avaliação com insumos de uso permitido, caixas anotadas, imagens sem rosto, negativos difíceis e divisões por identidade e evento. Congelar limiares antes do teste e medir AP de detecção, TAR/FMR, mAP, falsos agrupamentos, latência e intervalos por identidade. Tratar margens propostas no relatório facial como critérios de pesquisa a validar.
4. **Qualidade global.** Reavaliar os candidatos em fotografias autorizadas, cobrindo enquadramento, iluminação, sequências, cenas e quase duplicatas. Medir mAP, nDCG@10, recall, memória e latência por categoria. Isolar o efeito do pré-processamento dentro de cada arquitetura e exigir desempenho em casos anotados de teste.
5. **Decisão vetorial.** Comparar pgvector, Qdrant Server e Milvus Standalone na mesma máquina ou configuração dedicada. Variar 10 mil, 100 mil e 1 milhão de vetores, paralelismo, seletividade, parâmetros de índice, atualização e exclusão. Proposta inicial de triagem: recall@10 ≥ 0,98 por modalidade e escopo, zero resultados indevidos em testes de autorização, e metas de p95/p99 definidas pelo produto. Medir construção, RAM, disco, backup e restauração antes de escolher um serviço.
6. **Integração.** Revisar os diffs das branches experimentais e versionar os scripts, configurações, testes e relatórios aprovados. Os resultados brutos, imagens, pesos, índices e ambientes ficam externos ao Git. Os artefatos ficaram nas branches locais, sem commits ou push. A revisão para publicação pelo Engenheiro de Repositório ficou pendente após o consumo das duas passagens do vínculo. A frente Global teve a sessão interrompida na etapa de fechamento; o Orquestrador preservou as saídas, reproduziu os dois ensaios e registrou o relatório a partir dos arquivos verificados.

A referência de hardware foi Windows, Intel i7-12650H, 16 threads, aproximadamente 24 GiB de RAM e RTX 3050 Ti Laptop de 4 GiB. As medições de CPU dos pilotos se referem às condições descritas nos relatórios correspondentes. Não houve validação de produção, comparação de servidores em carga concorrente ou avaliação ponta a ponta com imagens privadas.
