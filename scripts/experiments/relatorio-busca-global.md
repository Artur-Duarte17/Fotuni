# Auditoria e experimentos de busca visual global

Data: 14/12/2026. Código auditado: snapshot local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não publicado no GitHub. Este relatório, os dois scripts sintéticos e o protocolo JSON foram publicados na branch `experimental/aud02-global-e55a2b5-public`; o commit inicial de publicação é `e6def332728365359e942633f4e78225d94a68b3`. A branch pública parte da `main` em `1e2adc19de7d9dfbab44247e333e8c00039d7c86` e não contém o snapshot de código auditado. Caminhos e números de linha de implementação abaixo referem-se ao checkout local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não à versão herdada da `main`.

## Estado da implementação

O caminho local cria um extrator ResNet50 com os pesos padrão do torchvision, remove a camada de classificação e aplica a transformação associada aos pesos. O pipeline calcula um embedding L2-normalizado por fotografia. O ranking usa cosseno exato e permite a exclusão da imagem de consulta pelo adaptador. As métricas do domínio incluem P@K, R@K e AP. O nDCG@10 desta etapa é calculado nos scripts experimentais. As referências de implementação no snapshot local são `scripts/retrieval/adapters/global_model.py:38`, `scripts/retrieval/adapters/index_store.py:21`, `scripts/retrieval/application/search.py:60` e `scripts/retrieval/domain/metrics.py:8`; não são links para a versão pública atual.

O histórico documenta o baseline ResNet50 e a hipótese de perda de conteúdo nas margens com o recorte central. A pesquisa profunda propõe modelos alternativos, verificações por tipo de similaridade e outras estratégias de preparação. As medições abaixo pertencem ao protocolo sintético desta etapa. As fontes locais foram `Fotuni_docs/EVOLUCAO_E_PENDENCIAS.md`, seção 2, e `Fotuni_docs/Pesquisa profunda/Recuperação Visual Global e Processamento Inteligente de Imagens para o Fotuni.md`; esses documentos não estão incluídos nesta branch pública.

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

A reprodução abaixo exige o checkout local do snapshot `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, que não está incluído na branch pública. Execute a partir da raiz desse checkout. O script usa o ambiente de referência para o ensaio ResNet50 e um ambiente isolado para os candidatos; os checkouts externos de DINOv2 e CLIP são fixados nos commits registrados no relatório. Os pesos são obtidos pelos scripts quando não estão no cache.

```powershell
$fotuniCheckout = (Get-Location).Path
$fotuniSourceCommit = (& git -C $fotuniCheckout rev-parse HEAD).Trim()
if ($fotuniSourceCommit -ne 'e55a2b5771200d629e94bc37dfcca8ba7b56905f') { throw 'Use o checkout local do snapshot e55a2b5; a branch pública não contém esse código.' }
$fotuniPython = Join-Path $fotuniCheckout 'laboratorio/cibir_gpu/Scripts/python.exe'
if (-not (Test-Path $fotuniPython)) { throw 'Interpretador de referência não encontrado.' }
$fotuniResearchRoot = Join-Path $env:TEMP 'fotuni-global-e55a2b5'
$fotuniCandidateVenv = Join-Path $fotuniResearchRoot 'candidate-venv'
$fotuniCandidatePython = Join-Path $fotuniCandidateVenv 'Scripts/python.exe'
$fotuniDino = Join-Path $fotuniResearchRoot 'dinov2'
$fotuniClip = Join-Path $fotuniResearchRoot 'CLIP'
$fotuniOutPreparo = Join-Path $fotuniResearchRoot 'output-preparo'
$fotuniOutCandidatos = Join-Path $fotuniResearchRoot 'output-candidatos'
New-Item -ItemType Directory -Path $fotuniResearchRoot,$fotuniOutPreparo,$fotuniOutCandidatos -Force | Out-Null
if (-not (Test-Path $fotuniCandidatePython)) { py -3.10 -m venv $fotuniCandidateVenv }
& $fotuniCandidatePython -m pip install --extra-index-url https://download.pytorch.org/whl/cu128 "torch==2.11.0+cu128" "torchvision==0.26.0+cu128" "Pillow==12.2.0" "numpy==2.2.6" "ftfy==6.3.1" "regex==2024.11.6" "tqdm==4.68.3" "packaging==26.3"
if (-not (Test-Path $fotuniDino)) { git clone --no-checkout https://github.com/facebookresearch/dinov2.git $fotuniDino }
git -C $fotuniDino checkout --detach 7764ea0f912e53c92e82eb78a2a1631e92725fc8
if (-not (Test-Path $fotuniClip)) { git clone --no-checkout https://github.com/openai/CLIP.git $fotuniClip }
git -C $fotuniClip checkout --detach d05afc436d78f1c48dc0dbf8e5980a9d471f35f6
& $fotuniPython -B scripts/experiments/global_preprocessing_synthetic.py --output-dir $fotuniOutPreparo --device cpu
& $fotuniCandidatePython -B scripts/experiments/global_candidates_synthetic.py --output-dir $fotuniOutCandidatos --dinov2-repo $fotuniDino --clip-repo $fotuniClip
```

As primeiras execuções ficaram em diretórios temporários definidos por `$fotuniOutPreparo` e `$fotuniOutCandidatos`. A verificação da versão final passou nos dois comandos, com métricas gerais e por categoria idênticas às primeiras execuções. O DINOv2 emitiu aviso de que xFormers não estava disponível, usando o caminho alternativo em CPU. Os arquivos de verificação podem ser mantidos em um diretório temporário separado, com subdiretórios para preparo e candidatos. Os scripts verificam IDs disjuntos, dimensão das amostras, embeddings finitos e normalizados e métricas no intervalo esperado. A próxima avaliação deve fixar protocolo e candidatos em desenvolvimento, usar eventos ou famílias independentes na avaliação final e medir relevância por categoria, variação entre consultas, latência p95 e pico de memória.

## Publicação e escopo

Os artefatos publicados nesta branch são `scripts/experiments/global_preprocessing_synthetic.py`, `scripts/experiments/global_candidates_synthetic.py`, `scripts/experiments/global_synthetic_protocol.json` e este relatório. A branch `experimental/aud02-global-e55a2b5-public` teve como commit inicial de publicação `e6def332728365359e942633f4e78225d94a68b3` e parte da `main` em `1e2adc19de7d9dfbab44247e333e8c00039d7c86`. O snapshot de código auditado `e55a2b5771200d629e94bc37dfcca8ba7b56905f` e os documentos locais citados como fontes não foram publicados nesta branch. Os resultados brutos permanecem fora do Git.

## Validação da correção do PR #6 em 14/12/2026

Na nona família, a rotação da quase duplicata consultava a posição 8 de uma lista com oito paletas. A cor de preenchimento agora usa o mesmo índice modular de `make_scene()`. O teste de regressão reproduziu o `IndexError` antes da correção e passou depois. A suíte completa passou com 102 testes.

Execute na raiz da branch experimental pública, com `$fotuniPython` apontando para o interpretador do ambiente de referência descrito acima. A versão anterior do script vem do commit público `946c12f`.

```powershell
$fotuniAudit = Join-Path $env:TEMP ("fotuni-aud02-pr6-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $fotuniAudit | Out-Null
$fotuniOriginal = Join-Path $fotuniAudit 'original.py'
git show 946c12f:scripts/experiments/global_preprocessing_synthetic.py |
    Set-Content -Encoding utf8 $fotuniOriginal
& $fotuniPython -B $fotuniOriginal --output-dir (Join-Path $fotuniAudit 'before-8') --device cpu --families 8
& $fotuniPython -B -m unittest discover -s tests
& $fotuniPython -B scripts/experiments/global_preprocessing_synthetic.py --output-dir (Join-Path $fotuniAudit 'after-8') --device cpu --families 8
& $fotuniPython -B scripts/experiments/global_preprocessing_synthetic.py --output-dir (Join-Path $fotuniAudit 'after-9') --device cpu --families 9
```

| Famílias por categoria | Consultas | Galeria | mAP recorte padrão | mAP letterbox | mAP redimensionamento direto |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 24 | 72 | 0,8990 | 0,8304 | 0,9838 |
| 9 | 27 | 81 | 0,8512 | 0,7857 | 0,9362 |

Com oito famílias, as métricas gerais e por categoria coincidiram exatamente entre as duas execuções. As 21 métricas da tabela histórica de preparação coincidiram na precisão publicada. Os 96 PNGs e os três CSVs de ranking também tiveram SHA-256 idênticos entre as execuções. Com nove famílias, a galeria cresceu e a relevância continuou definida por categoria e família. A comparação excluiu tempos de execução, que variam com a carga da máquina. A validação usou imagens sintéticas e ResNet50 em CPU.
