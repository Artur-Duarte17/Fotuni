# Fotuni — relatório consolidado da etapa experimental

Snapshot histórico de 14/12/2026 no commit local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não publicado no GitHub. Este relatório foi publicado na branch `experimental/aud02-baseline-e55a2b5-public`; o commit inicial de publicação é `f547bb02ab3c8a131361349f7f119ae8c353727e`. A branch pública parte da `main` em `1e2adc19de7d9dfbab44247e333e8c00039d7c86` e contém somente os dois relatórios Markdown do baseline; não inclui o snapshot de código nem os logs brutos. Os caminhos de código e documentos citados neste relatório referem-se ao checkout local de pesquisa `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não ao código herdado da `main`. O [relatório do baseline](auditoria-baseline.md) registra a auditoria de implementação, os comandos e a aprovação de 111 testes e 73 subtestes nesse snapshot. A verificação CUDA EX-007 passou com PyTorch e ONNX Runtime. Uma validação separada da base pública registrou 101 testes e 71 subtestes no commit `1e2adc19de7d9dfbab44247e333e8c00039d7c86`; não são resultados da mesma execução. As três frentes executaram em worktrees de pesquisa independentes.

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

**Artefatos publicados.** Branch `experimental/aud02-facial-e55a2b5-public`, commit inicial `28359d4f4e7d665db091c7192b96a779b35422ee`. A branch contém o relatório, os scripts e os testes do piloto facial. O snapshot de código auditado `e55a2b5771200d629e94bc37dfcca8ba7b56905f` não foi incluído nesta publicação.

## Busca visual global

O extrator atual é ResNet50 ImageNet V2, com um descritor normalizado de 2.048 dimensões por fotografia. Foram executados em CPU dois ensaios pareados com 24 consultas e 72 imagens sintéticas na galeria, cobrindo composição, sequência e quase duplicata.

| Modelo e preparo | Dimensão | mAP | Recall@10 | nDCG@10 |
| --- | ---: | ---: | ---: | ---: |
| ResNet50, preparo padrão com recorte central | 2.048 | 0,8990 | 1,0000 | 0,9505 |
| DINOv2 ViT-S/14, token CLS | 384 | 0,6928 | 0,9028 | 0,8100 |
| CLIP ViT-B/32, codificador de imagem | 512 | 0,6638 | 0,7639 | 0,7489 |

No ensaio de pré-processamento da mesma ResNet50, recorte central, letterbox e redimensionamento direto para 224 × 224 obtiveram mAP de 0,8990, 0,8304 e 0,9838. As formas do conjunto favorecem preservação do enquadramento e controles simples. Os três modelos ficaram acima de 0,93 de AP médio para quase duplicatas. Para a próxima comparação, mantenha imagens e relevância pareadas, divida por evento ou família e reporte também as categorias em que cada candidato perde qualidade. A documentação do DINOv2 descreve licença Apache 2.0 para o código e os pesos de visão usados. O repositório CLIP publica licença MIT e condições de uso no seu model card. [DINOv2](https://github.com/facebookresearch/dinov2#license) · [CLIP](https://github.com/openai/CLIP)

**Artefatos publicados.** Branch `experimental/aud02-global-e55a2b5-public`, commit inicial `e6def332728365359e942633f4e78225d94a68b3`. A branch contém os dois scripts sintéticos, o protocolo JSON e este relatório. As métricas gerais e por categoria foram reproduzidas com os scripts finais. A verificação também corrigiu a URL do checkpoint CLIP no metadado, conferida com o SHA-256 oficial. O snapshot de código auditado `e55a2b5771200d629e94bc37dfcca8ba7b56905f` não foi incluído nesta publicação.

## Infraestrutura vetorial

A busca atual mantém NPY/CSV e pontuação exata em memória, com índices distintos por modalidade. Na carga sintética foram 10.000 vetores por dimensão, separados em 16 escopos de cliente/evento. Foram usadas 96 consultas por dimensão, top-10, aproximadamente 625 vetores por escopo e uma thread. As latências abaixo são de implementações locais sob esse protocolo.

| Método | Recall@10 d=512 / d=2.048 | Latência p50 em ms d=512 / d=2.048 |
| --- | --- | --- |
| NumPy exata | 1,0000 / 1,0000 | 1,001 / 3,269 |
| FAISS HNSW | 0,9948 / 0,9865 | 0,133 / 0,559 |
| FAISS IVFFlat, 8 probes | 0,6990 / 0,6646 | 0,042 / 0,385 |
| Qdrant Client local embutido | 1,0000 / 1,0000 | 220,222 / 381,665 |

Nenhuma consulta do ensaio retornou resultado fora do escopo aplicado. Essa verificação cobre a carga sintética do benchmark. A autorização do produto ainda precisa ser validada no servidor. Milvus Lite abriu em Windows, mas o ensaio com HNSW foi interrompido após erro gRPC e não produziu métricas utilizáveis. PostgreSQL/pgvector, Qdrant Server e Milvus Standalone ou distribuído ficaram pendentes. A comparação local mede algoritmos e runtimes distintos; a seleção de banco requer uma carga pareada entre serviços. [pgvector](https://github.com/pgvector/pgvector) · [Qdrant](https://qdrant.tech/documentation/manage-data/indexing/) · [Milvus](https://milvus.io/docs/index-explained.md)

**Artefatos publicados.** Branch `experimental/aud02-vetorial-e55a2b5-public`, commit inicial `d3dc6413daac5063ad7ba4c00bf6aab7acd65552`. A branch contém este relatório e os três scripts em `scripts/experiments/`. O relatório inclui p95/p99, uso de RAM onde medido, configurações e falhas. O snapshot de código auditado `e55a2b5771200d629e94bc37dfcca8ba7b56905f` não foi incluído nesta publicação.

## Arquitetura e próximos experimentos

1. **Baseline do laboratório.** Preservar a busca exata e as modalidades independentes. Identificar cada índice por modalidade, versão de modelo e dimensão. Validar a correspondência do manifesto com os metadados antes de carregar. Usar o ranking exato como referência matemática para ANN.
2. **Limites do produto.** Manter a proposta documentada de API modular, worker de processamento e armazenamento de objetos. A autorização do servidor deve derivar conta e evento da sessão e aplicar o escopo a toda consulta vetorial. Metadados e exclusões pertencem ao domínio de mídia. Versões de índice, embeddings e filtros permanecem próprios de cada modalidade.
3. **Qualidade facial.** Preparar avaliação com insumos de uso permitido, caixas anotadas, imagens sem rosto, negativos difíceis e divisões por identidade e evento. Congelar limiares antes do teste e medir AP de detecção, TAR/FMR, mAP, falsos agrupamentos, latência e intervalos por identidade. Tratar margens propostas no relatório facial como critérios de pesquisa a validar.
4. **Qualidade global.** Reavaliar os candidatos em fotografias autorizadas, cobrindo enquadramento, iluminação, sequências, cenas e quase duplicatas. Medir mAP, nDCG@10, recall, memória e latência por categoria. Isolar o efeito do pré-processamento dentro de cada arquitetura e exigir desempenho em casos anotados de teste.
5. **Decisão vetorial.** Comparar pgvector, Qdrant Server e Milvus Standalone na mesma máquina ou configuração dedicada. Variar 10 mil, 100 mil e 1 milhão de vetores, paralelismo, seletividade, parâmetros de índice, atualização e exclusão. Proposta inicial de triagem: recall@10 ≥ 0,98 por modalidade e escopo, zero resultados indevidos em testes de autorização, e metas de p95/p99 definidas pelo produto. Medir construção, RAM, disco, backup e restauração antes de escolher um serviço.
6. **Integração.** Os relatórios, scripts, testes e configurações de pesquisa aprovados foram publicados em branches públicas independentes: baseline `experimental/aud02-baseline-e55a2b5-public`, facial `experimental/aud02-facial-e55a2b5-public`, global `experimental/aud02-global-e55a2b5-public` e vetorial `experimental/aud02-vetorial-e55a2b5-public`. As quatro branches foram criadas a partir da `main` pública no commit `1e2adc19de7d9dfbab44247e333e8c00039d7c86`; elas preservam os artefatos de pesquisa, mas não incluem o snapshot local de código `e55a2b5771200d629e94bc37dfcca8ba7b56905f`. Resultados brutos, fotografias, pesos, índices e ambientes permanecem externos ao Git. A publicação não realizou merge nem deploy; a integração depende de revisão dos Pull Requests.

A referência de hardware foi Windows, Intel i7-12650H, 16 threads, aproximadamente 24 GiB de RAM e RTX 3050 Ti Laptop de 4 GiB. As medições de CPU dos pilotos se referem às condições descritas nos relatórios correspondentes. Não houve validação de produção, comparação de servidores em carga concorrente ou avaliação ponta a ponta com imagens privadas.
