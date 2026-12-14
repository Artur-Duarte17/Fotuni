# Auditoria e experimentos de busca visual global

Data: 14/12/2026. Código auditado: `e55a2b5771200d629e94bc37dfcca8ba7b56905f`. Branch `experimental/fotuni-global-e55a2b5`. Os experimentos avaliam descritores da imagem inteira. O protocolo e as configurações estão em [global_synthetic_protocol.json](global_synthetic_protocol.json).

## Estado da implementação

O caminho local cria um extrator ResNet50 com os pesos padrão do torchvision, remove a camada de classificação e aplica a transformação associada aos pesos. O pipeline calcula um embedding L2-normalizado por fotografia. O ranking usa cosseno exato e permite a exclusão da imagem de consulta pelo adaptador. As métricas do domínio incluem P@K, R@K e AP. O nDCG@10 desta etapa é calculado nos scripts experimentais. [Extrator](../retrieval/adapters/global_model.py#L38) · [Armazenamento](../retrieval/adapters/index_store.py#L21) · [Ranking](../retrieval/application/search.py#L60) · [Métricas](../retrieval/domain/metrics.py#L8)

O histórico documenta o baseline ResNet50 e a hipótese de perda de conteúdo nas margens com o recorte central. A pesquisa profunda propõe modelos alternativos, verificações por tipo de similaridade e outras estratégias de preparação. As medições abaixo pertencem ao protocolo sintético desta etapa. [Evolução, seção 2](../../Fotuni_docs/EVOLUCAO_E_PENDENCIAS.md#L75) · [Pesquisa profunda](../../Fotuni_docs/Pesquisa%20profunda/Recuperação%20Visual%20Global%20e%20Processamento%20Inteligente%20de%20Imagens%20para%20o%20Fotuni.md)

## Protocolo

A hipótese foi que mudar o preparo ou o extrator altera de forma mensurável a ordem de recuperação, com resultados distintos por categoria. O gerador usa a semente 20261214 e produz composições, sequências e quase duplicatas sintéticas. Cada categoria tem oito famílias, com uma variante como consulta e três variantes relevantes na galeria. Os 24 IDs de consulta são disjuntos dos 72 IDs de galeria. O ranking usa a galeria completa e a relevância é binária, conferida por categoria e família. O limite de P@10 nesse desenho é 0,30, devido aos três relevantes por consulta.

No ensaio de preparo, o modelo, os pesos e as consultas foram fixados. Variou-se o recorte central oficial, o letterbox preenchido pela média do ImageNet e o redimensionamento direto para 224 × 224. No ensaio de candidatos, foi aplicada a preparação de inferência de cada modelo. Esse desenho compara configurações completas de inferência e não isola o efeito da arquitetura. DINOv2 usa resize 256 no lado menor, recorte 224 e normalização ImageNet. CLIP usa o preparo de `clip.load`. Os candidatos usam CPU, lote de 8 e quatro threads PyTorch. O gerador não usa imagens de acervos externos.

## Resultados

| ResNet50, preparação | mAP | mAP composição | mAP sequência | mAP quase duplicata | P@10 | R@10 | nDCG@10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Recorte padrão | 0,8990 | 0,9236 | 0,7733 | 1,0000 | 0,3000 | 1,0000 | 0,9505 |
| Letterbox 224 | 0,8304 | 0,7304 | 0,7851 | 0,9757 | 0,2958 | 0,9861 | 0,9117 |
| Redimensionamento direto 224 | 0,9838 | 1,0000 | 0,9514 | 1,0000 | 0,3000 | 1,0000 | 0,9922 |

| Candidato, preparo próprio | Dimensão | mAP | mAP composição | mAP sequência | mAP quase duplicata | P@10 | R@10 | nDCG@10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ResNet50 ImageNet V2 | 2.048 | 0,8990 | 0,9236 | 0,7733 | 1,0000 | 0,3000 | 1,0000 | 0,9505 |
| DINOv2 ViT-S/14, CLS | 384 | 0,6928 | 0,5514 | 0,5924 | 0,9347 | 0,2708 | 0,9028 | 0,8100 |
| CLIP ViT-B/32, codificador de imagem | 512 | 0,6638 | 0,5147 | 0,4974 | 0,9792 | 0,2292 | 0,7639 | 0,7489 |

O primeiro ensaio de candidatos levou, para extração das 24 consultas e da galeria de 72 imagens, respectivamente, 2,58 s e 7,13 s na ResNet50, 3,47 s e 8,37 s no DINOv2 e 1,95 s e 5,30 s no CLIP. Os tempos incluem o caminho de extração e dependem da carga da máquina. A amostra por categoria tem oito consultas sintéticas e três variantes relacionadas por família. Os resultados servem para verificar sensibilidade e viabilidade do protocolo. Um ranking de modelos para fotografias reais requer diversidade de cenas, outras proporções, resolução, recortes e anotações humanas.

## Rastreabilidade e reprodução

Equipamento: Windows, Intel i7-12650H com 16 threads, cerca de 24 GiB de RAM. GPU presente, RTX 3050 Ti Laptop de 4 GiB, sem uso nestes ensaios. Python 3.10.20, PyTorch 2.11.0+cu128, torchvision 0.26.0+cu128, Pillow 12.2.0, NumPy 2.2.6. O ambiente isolado de candidatos adiciona ftfy 6.3.1, regex 2024.11.6, tqdm 4.68.3 e packaging 26.3. O DINOv2 foi usado no commit `7764ea0f912e53c92e82eb78a2a1631e92725fc8` e CLIP em `d05afc436d78f1c48dc0dbf8e5980a9d471f35f6`.

| Checkpoint | SHA-256 |
| --- | --- |
| ResNet50 IMAGENET1K_V2 | `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` |
| DINOv2 ViT-S/14 | `b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9` |
| CLIP ViT-B/32 | `40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af` |

A versão inicial do script anotava uma URL incorreta no manifesto CLIP. A biblioteca usada para inferência carregou o checkpoint a partir da URL oficial. A verificação conferiu o SHA-256 do arquivo e corrigiu a URL declarada no script. O teste de reprodução usa o mesmo arquivo já verificado, com resultados em destino novo. [Catálogo de checkpoints CLIP na revisão usada](https://github.com/openai/CLIP/blob/d05afc436d78f1c48dc0dbf8e5980a9d471f35f6/clip/clip.py#L36)

A documentação oficial do DINOv2 indica Apache 2.0 para os pesos e o código do modelo visual em uso. O repositório CLIP publica licença MIT e um model card com limites de implantação. Esta etapa conferiu os identificadores e fontes dos artefatos. A elegibilidade para um uso comercial específico, incluindo proveniência dos dados de treinamento e termos do checkpoint ResNet50, segue para revisão antes de uma decisão de lançamento. [DINOv2](https://github.com/facebookresearch/dinov2#license) · [CLIP model card](https://github.com/openai/CLIP/blob/main/model-card.md) · [Pesos do torchvision](https://pytorch.org/vision/stable/models/generated/torchvision.models.resnet50.html)

A partir da raiz do worktree, use o Python de referência para o primeiro ensaio e o Python do venv experimental com os pacotes acima para os candidatos. Aponte as variáveis para diretórios externos ao Git. `$fotuniDino` e `$fotuniClip` devem apontar para checkouts das revisões registradas. Os scripts baixam os pesos oficiais quando o cache não está preenchido.

```powershell
& $fotuniPython -B scripts/experiments/global_preprocessing_synthetic.py --output-dir $fotuniOutPreparo --device cpu
& $fotuniCandidatePython -B scripts/experiments/global_candidates_synthetic.py --output-dir $fotuniOutCandidatos --dinov2-repo $fotuniDino --clip-repo $fotuniClip
```

As primeiras execuções ficaram em diretórios temporários definidos por `$fotuniOutPreparo` e `$fotuniOutCandidatos`. A verificação da versão final passou nos dois comandos, com métricas gerais e por categoria idênticas às primeiras execuções. O DINOv2 emitiu aviso de que xFormers não estava disponível, usando o caminho alternativo em CPU. Os arquivos de verificação podem ser mantidos em um diretório temporário separado, com subdiretórios para preparo e candidatos. Os scripts verificam IDs disjuntos, dimensão das amostras, embeddings finitos e normalizados e métricas no intervalo esperado. A próxima avaliação deve fixar protocolo e candidatos em desenvolvimento, usar eventos ou famílias independentes na avaliação final e medir relevância por categoria, variação entre consultas, latência p95 e pico de memória.
