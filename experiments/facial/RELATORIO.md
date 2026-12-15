# Fotuni — auditoria e piloto de busca facial

Pesquisa original de 14/12/2026 sobre o snapshot local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, que não foi publicado no GitHub. Este relatório e os cinco arquivos auxiliares foram publicados na branch `experimental/aud02-facial-e55a2b5-public`; o commit inicial de publicação é `28359d4f4e7d665db091c7192b96a779b35422ee`. A branch pública foi criada a partir da `main` em `1e2adc19de7d9dfbab44247e333e8c00039d7c86` e não contém o snapshot de código auditado. Os caminhos e números de linha da auditoria referem-se ao checkout local `e55a2b5771200d629e94bc37dfcca8ba7b56905f`, não à implementação herdada da `main`. Os ensaios com Face Synthetics, DigiFace-1M e pesos públicos do InsightFace são **pesquisa não comercial**. O acordo da Microsoft também restringe o uso dos resultados em ofertas comerciais e na melhoria de produtos ou serviços. O cenário de vetores gerados pelo script independe desses materiais.

## Auditoria da implementação

| Etapa | Evidência em e55a2b5 |
| --- | --- |
| Detecção e alinhamento | `scripts/retrieval/adapters/face_model.py:20–44` instancia `FaceAnalysis(name="buffalo_l")` e configura tamanho e provedor. O InsightFace 0.2.1 instalado, em `app/face_analysis.py:52–86`, usa confiança de detecção padrão 0,50, entrega pontos do detector e chama `face_align.norm_crop` antes do reconhecedor. O registro do projeto associa o detector SCRFD a `det_10g.onnx` e o reconhecedor ArcFace a `w600k_r50.onnx`. |
| Consulta e embeddings | `face_model.py:68–99` lê a imagem e extrai a face escolhida. `scripts/retrieval/domain/face_policy.py:13–77` ordena por y/x, permite maior face, índice explícito ou caixa que contém o ponto anotado e normaliza o vetor em L2. O CLI oferece escolhas de maior face e índice. |
| Indexação | `scripts/face/01_index_faces.py:120–168` percorre as faces detectadas e salva vetores com embedding e linhas de metadados correspondentes. `scripts/retrieval/adapters/index_store.py:9–18` lê NPY/CSV e verifica a contagem de linhas. No fluxo atual a associação depende da ordem de linhas. |
| Ranking e agregação | `scripts/retrieval/domain/similarity.py:6–21` renormaliza matrizes e consulta e usa produto interno. `scripts/retrieval/application/search.py:9–57` exclui fotos, aplica limiar inclusivo, conserva o rosto com maior pontuação de cada foto e só então aplica top-k. A pontuação empatada carece de desempate explícito. `scripts/retrieval/adapters/search_gateway.py:14–33` e `files.py:140–172` resolvem as exclusões por caminho e SHA-256 quando disponível. |
| Configurações | `scripts/face/02_search_person.py:21–32` usa 640, top-10 e limiar de cosseno 0,35. `scripts/app/streamlit_app.py:113–120` usa 0,35 no perfil pessoal e inicializa o controle do perfil Pesquisa em −1, sentinela para desativar o corte. Limiar de detecção e limiar de recuperação são controles distintos. |
| Métricas e testes rastreados | `scripts/retrieval/domain/metrics.py:8–37,85–135` implementa Precision@K com denominador K, Recall@K e AP com o total de relevantes e mAP como média por consulta. A implementação retorna zero para consultas sem relevantes. `tests/test_retrieval_methodology.py:135–151,226–252` cobre denominadores, armazenamento e exclusão de todos os rostos da foto de consulta. |
| Clustering, verificação e benchmark | A busca no código Python rastreado não encontrou pipeline de agrupamento facial nem uso dos candidatos de clustering. A pesquisa profunda propõe componentes conectados, aglomeração e HDBSCAN. O piloto adiciona verificações e clustering no escopo experimental. |

O histórico Gallagher registra **mAP facial 0,952261** em 20 consultas selecionadas numa coleção compartilhada; duas saíram da mesma foto. A seleção dependia de frequência e preparação válida da face. O histórico também registra validação do ambiente GPU em 12/12/2026. Consulte `Fotuni_docs/EVOLUCAO_E_PENDENCIAS.md:21–25,64–70,103–106,135–145` e `Fotuni_docs/dados_modelos_privacidade.md:13–19`. As pontuações brutas, o ZIP histórico e os índices existentes ficaram fora da auditoria. A cópia versionada de `Fotuni_docs/Pesquisa profunda/Pesquisa profunda sobre reconhecimento facial, detecção e agrupamento de rostos para o Fotuni.md` foi consultada, especialmente as seções de shortlist e agrupamento. A consulta usou a cópia Git, sem verificar o espelho no Drive. O worktree não tinha índice local do CodeGraph. A Biblioteca de Software foi consultada pelo `AGENTS.md § Entrada e descoberta` e pelo catálogo para localizar referências pertinentes; as evidências técnicas aqui vêm do checkout e das fontes originais.

## Experimentos com vetores gerados

**Ranking.** Um caso de referência incluiu dois rostos elegíveis da foto A, uma foto irrelevante entre as relevantes, uma relevante na fronteira exata de 0,75 e outra relevante ausente do índice. Fotos da consulta e da cópia foram excluídas por IDs sintéticos na entrada do domínio. A ordem observada foi A (0,9375, ID de rosto `face-4`), irrelevante (0,875), B (0,75). P@3 = 2/3, P@5 = 2/5, R@3 = 2/3, FP@3 = 1 e AP = (1 + 2/3) / 3 = 0,5556. A consulta sem relevantes retornou AP 0, e a mAP sobre as duas consultas foi 0,2778. Para relatórios científicos, registrar a regra de inclusão de consultas sem relevantes junto da mAP.

**Pares.** Calibração 22871 e teste 22872, cada um com 12 identidades geradas, 8 vetores de 512 dimensões por identidade e 4.224 pares negativos e 336 positivos. Seis blocos criam negativos difíceis com direção compartilhada. A seleção na calibração maximiza TAR para FMR observada ≤1%, com desempate por menor FMR e maior limiar. Em teste, 0,660 produziu TP=336, FN=0, FP=0 e TN=4.224. Como referência na mesma amostra, o valor padrão 0,35 produziu TP=336, FN=0, FP=96 e TN=4.128 (FMR 2,27%). A geometria construída facilita a separação e o desempenho depende dessa escolha.

**Agrupamento.** Referência por componentes conectados. Comparações com ligação completa e HDBSCAN. Limiares de cosseno testados em 0,70/0,78/0,84/0,90/0,95/0,98; tamanho mínimo HDBSCAN em 4/6/8/10, com `min_samples=3`. Seleção na calibração favorece precisão de pares ≥0,95 e então recall. O ARI conta cada abstenção como grupo unitário.

| Método | Parâmetro congelado | TP / FP / FN no teste | Precisão / recall de pares | ARI | Não atribuídos |
| --- | --- | --- | --- | --- | --- |
| Componentes | 0,70 | 320 / 0 / 16 | 1,000 / 0,952 | 0,974 | 0 |
| Ligação completa | 0,70 | 144 / 0 / 192 | 1,000 / 0,429 | 0,581 | 0 |
| HDBSCAN | tamanho mínimo 4 | 144 / 0 / 192 | 1,000 / 0,429 | 0,581 | 0 |

A calibração e o teste coincidiram nos agregados de clustering; a geometria compartilhada do gerador limita esse resultado. Em um contraexemplo determinístico com quatro rostos, uma ligação entre identidades provocou quatro pares falsos por transitividade dos componentes. Ligação completa separou corretamente as duas identidades naquele caso. O scikit-learn emitiu avisos quando candidatos de calibração formaram muitos singletons.

## Fontes, pesos e permissões

| Item | Proveniência e verificação | Pesquisa e elegibilidade comercial |
| --- | --- | --- |
| Face Synthetics | [Microsoft, amostra oficial de 100 imagens e documentação](https://github.com/microsoft/FaceSynthetics#downloading-the-dataset). Wood et al., ICCV 2021. SHA-256 do ZIP `80ffe37d8a5940d59a7384c201a2a38d4741f2f3c51eef46ebb28218a7b0ca2f`. | [R-UDA v1](https://github.com/microsoft/FaceSynthetics/blob/main/LICENSE.txt) para pesquisa computacional não comercial, com restrições também para o uso dos resultados em produtos e serviços. |
| DigiFace-1M | [Microsoft, arquivo de cinco imagens por identidade](https://github.com/microsoft/DigiFace1M#downloading-the-dataset). [Bae et al., WACV 2023](https://openaccess.thecvf.com/content/WACV2023/papers/Bae_DigiFace-1M_1_Million_Digital_Face_Images_for_Face_Recognition_WACV_2023_paper.pdf). ETag `"0x8DD0F91A40CD256"`, 120 PNGs das 24 primeiras identidades do recorte. O manifesto externo registra SHA-256 por PNG. | [R-UDA v1](https://github.com/microsoft/DigiFace1M/blob/main/LICENSE), com as mesmas restrições de pesquisa e de uso dos resultados. |
| SCRFD e ArcFace | [Pacote público buffalo_l, release v0.7](https://github.com/deepinsight/insightface/releases/tag/v0.7). `det_10g.onnx` SHA-256 `5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91`; `w600k_r50.onnx` SHA-256 `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43`. [SCRFD, ICLR 2022](https://arxiv.org/abs/2105.04714) e [ArcFace, CVPR 2019](https://arxiv.org/abs/1801.07698). | [InsightFace](https://github.com/deepinsight/insightface#license) disponibiliza o código sob MIT e os pesos públicos para pesquisa não comercial. Uso comercial dos pesos requer licença separada. |
| YuNet | [OpenCV Zoo, revisão 47534e2](https://github.com/opencv/opencv_zoo/tree/47534e27c9851bb1128ccc0102f1145e27f23f98/models/face_detection_yunet), `face_detection_yunet_2026may.onnx` FP32, SHA-256 `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0`. | A [licença MIT da pasta](https://github.com/opencv/opencv_zoo/blob/47534e27c9851bb1128ccc0102f1145e27f23f98/models/face_detection_yunet/LICENSE) cobre os arquivos e permite uso comercial com os avisos aplicáveis. |
| SFace | [OpenCV Zoo, revisão 48b10fa](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface), `face_recognition_sface_2021dec.onnx` FP32, SHA-256 `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79`. [SFace, IEEE TIP](https://ieeexplore.ieee.org/document/9318547). | A [licença publicada na pasta é Apache 2.0](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/LICENSE). A proveniência de treinamento permanece pendente para decisão comercial. A [discussão no OpenCV Zoo](https://github.com/opencv/opencv_zoo/issues/318) aborda a proveniência dos pesos. |

SCRFD ajusta a amostragem e a distribuição de computação para a tarefa de detecção. YuNet oferece um detector leve de cinco pontos com integração direta no OpenCV. ArcFace otimiza uma margem angular aditiva, enquanto SFace modula as forças intra e interclasse com restrições sigmoides. Esses trabalhos fundamentam a seleção de baselines. Os resultados publicados usam protocolos próprios e não foram usados como valores medidos pelo Fotuni.

## Inferência com renderizações Face Synthetics

O piloto usou os 100 quadros públicos e repetiu cada quadro num canvas de 512×512 com o conteúdo em 512, 128 e 64 pixels. O SCRFD usou entrada 640, e o YuNet recebeu o canvas em 512. Ambos usaram confiança nominal 0,5 em suas próprias escalas e configuração padrão de supressão do adaptador, com NMS 0,3 especificado para YuNet. Uma caixa conta como acerto se contém o ponto médio das pupilas anotadas; a mais próxima do ponto médio é escolhida em caso de múltiplas caixas. O erro normalizado é a média da distância dos cinco pontos anotados e preditos, dividida pela distância entre as pupilas. Os pontos do conjunto são projeções 3D e podem diferir semanticamente dos pontos do detector. A métrica é calculada somente para acertos. Cada modelo aqueceu com um quadro em cada condição. A tabela descreve uma execução, sem expectativa de estabilidade entre execuções.

| Conteúdo no canvas | Distância mediana entre pupilas | Acertos SCRFD / YuNet | NME mediano SCRFD / YuNet | CPU p50/p95 SCRFD | CPU p50/p95 YuNet |
| --- | --- | --- | --- | --- | --- |
| 512 px | 68,89 px | 100/100 · 100/100 | 0,064 · 0,128 | 452,5 / 561,3 ms | 37,8 / 56,9 ms |
| 128 px | 17,22 px | 100/100 · 99/100 | 0,080 · 0,170 | 454,1 / 587,5 ms | 36,4 / 62,7 ms |
| 64 px | 8,61 px | 91/100 · 80/100 | 0,099 · 0,261 | 457,6 / 614,1 ms | 37,8 / 66,3 ms |

Em 512 px, saíram 102 caixas SCRFD e 101 YuNet. O conjunto pode ter faces distratoras e falta anotação completa de caixas, de modo que a contagem excedente não estima falsos positivos. O YuNet teve p95 de 66,3 ms na condição menor, na qual o SCRFD encontrou 11 alvos adicionais. A diferença envolve pesos, runtime e resolução distintos; a conclusão vale para essas configurações.

Em um controle de reidentificação da **mesma renderização**, os dois modelos recuperaram 100/100 no top-1 a partir da versão reduzida, usando recortes alinhados pelos mesmos cinco pontos anotados. As saídas tiveram 512 dimensões no ArcFace e 128 no SFace. Somente o cálculo do embedding da consulta teve p50/p95 de 478,5/599,3 ms (ArcFace) e 48,1/66,0 ms (SFace). Essa tarefa mede estabilidade à redução no mesmo quadro e não possui negativos certificados por identidade. A versão YuNet dinâmica de 2026 foi observada funcionando no OpenCV 4.11 com canvas fixo. A documentação descreve o modelo de 2023 no caminho OpenCV 4.x e descreve compatibilidade do modelo de 2026 com o runtime ONNX do OpenCV 5.x. [Documento do modelo](https://github.com/opencv/opencv_zoo/blob/47534e27c9851bb1128ccc0102f1145e27f23f98/models/face_detection_yunet/README.md).

## Verificação e recuperação com DigiFace-1M

Foram usadas cinco renderizações distintas de cada uma das 24 identidades digitais. A semente 22873 sorteou 12 identidades para calibração e 12 exclusivas para teste. Em cada divisão, as vistas 0–2 compuseram a galeria e 3–4 foram as 24 consultas. Os reconhecedores receberam os recortes distribuídos pelo conjunto, à dimensão 112×112, sem uma nova etapa de detecção ou alinhamento. A grade de −1 a 1 com 401 passos escolheu o limiar que maximizou TAR com FMR observada ≤1% na calibração, com desempate pela menor FMR e pelo maior limiar. Por divisão, foram 72 pares positivos e 792 negativos. O teste usa o limiar congelado para cada modelo.

| Modelo | Limiar | Calibração TP / FP / FN / TN | Teste TP / FP / FN / TN | TAR / FMR no teste | mAP integral / após corte | Recall@3 integral / após corte |
| --- | --- | --- | --- | --- | --- | --- |
| ArcFace | 0,305 | 67 / 4 / 5 / 788 | 72 / 5 / 0 / 787 | 100,00% / 0,63% | 1,0000 / 1,0000 | 1,0000 / 1,0000 |
| SFace | 0,450 | 63 / 7 / 9 / 785 | 61 / 4 / 11 / 788 | 84,72% / 0,51% | 0,9826 / 0,8438 | 0,9444 / 0,8333 |

P@1 foi 1,000 para ambos, com e sem corte. Na condição filtrada, SFace rejeitou 11 pares relevantes e ArcFace conservou os 72. Os pares compartilham consultas e imagens da galeria, portanto as contagens são denominadores descritivos e não amostras independentes. Os resultados dependem de 12 identidades digitais de teste, uma divisão e três imagens candidatas por identidade. O protocolo usa uma face por foto e identidades presentes na galeria. Os limiares não têm validade demonstrada para pessoas reais, consultas ausentes, grandes coleções ou recortes gerados por detectores.

## Próxima avaliação de pesquisa

| Frente | Hipótese e desenho | Métricas e critério proposto |
| --- | --- | --- |
| Detecção e alinhamento | Comparar SCRFD 640 e YuNet em cenas com caixas completas e cinco pontos anotados, incluindo negativos sem rosto. Estratificar por largura do rosto, pose, oclusão e iluminação. Fixar imagens e candidatos por divisão. Selecionar tamanho e limiares na calibração e congelá-los antes do teste. | AP em IoU≥0,50 e AP50:95, recall por faixa de tamanho e NME interocular. Para triagem, exigir perda máxima de 2 pontos percentuais de recall por faixa prioritária e avaliar o intervalo pareado por cena. |
| Reconhecimento | Isolar o reconhecedor usando o mesmo recorte anotado. Repetir com as saídas de cada detector para medir efeito de falhas de detecção. Usar identidades distintas em calibração e teste, com pares difíceis e fotogramas independentes. | TAR a FMR de 1% e 0,1%, com contagens e IC95% por identidade. Candidatos só avançam para comparação nessa taxa quando a contagem independente de negativos sustentar a precisão do intervalo. Margem inicial de não inferioridade de 2 pontos percentuais de TAR no cenário primário. |
| Recuperação | Avaliar ranking exato por maior pontuação da foto e uma consulta com múltiplas referências da mesma identidade. Separar acervos ou eventos entre calibração e teste; excluir a foto de consulta e duplicatas também da relevância. Incluir consultas ausentes e fotos com múltiplos rostos. | AP/mAP e P/R@1,5,10 no ranking completo e na versão com corte; FP@K e cobertura, intervalo pareado reamostrado por evento e identidade. Critério inicial de mAP dentro de 0,02 da baseline e revisão individual dos falsos positivos no top-5. |
| Agrupamento | Comparar as três estratégias com identidades desbalanceadas, identidades unitárias, pontes e ruído. Reservar um conjunto independente de eventos ou identidades. Registrar cliques de revisão em zona incerta e analisar falsos merges por grupo. | Precisão/recall de pares, ARI, B-cubed, fração não atribuída e grupos mistos. Gate inicial de precisão de pares ≥0,99 e recall ≥0,80 com avaliação explícita da cobertura; metas sujeitas à aprovação antes da rodada. |
| Desempenho | Medir decode, detecção, alinhamento, reconhecimento, indexação e consulta por etapa e ponta a ponta. CPU com 1 thread e threads usuais, GPU com provedor observado, aquecimento, ≥3 repetições, volumes de 1k/10k/100k rostos e lotes de tamanhos diferentes. | p50/p95/p99, throughput e pico RSS/VRAM. Com qualidade dentro das margens, triagem inicial por ganho ≥20% no p95, ou ganho de qualidade material dentro do orçamento medido. |

**Pendências.** Um protocolo de acervo real exige autorização dos dados e pesos aplicáveis à finalidade, rótulos de identidade e caixa, quantificação de erros e resultados por evento. Os ensaios de GPU em inferência facial, consumo por etapa, variabilidade entre repetições e recuperação end-to-end em fotos reais permanecem pendentes. Para outro experimento, usar worktree dedicado a partir do commit aprovado, um escritor, ambiente do lock, armazenamento externo, partições registradas e hashes de dados/pesos.

## Reprodução e arquivos

Windows 11 Home, Intel Core i7-12650H (10 núcleos, 16 threads lógicas), 23,7 GiB de RAM reportada e RTX 3050 Ti Laptop 4 GiB, driver 621.47. Os pilotos de inferência executaram em CPU, com OpenCV em uma thread e ONNX Runtime CPU com uma thread intra-op e uma inter-op. Versões do lock verificadas no ambiente existente: Python 3.10.20, NumPy 2.2.6, pandas 2.3.3, SciPy 1.15.3, scikit-learn 1.7.2, InsightFace 0.2.1, OpenCV 4.11.0 e ONNX Runtime 1.23.2. Pytest 9.2.0. Nenhuma instalação foi necessária.

Execute no worktree de pesquisa. O diretório temporário precisa ficar fora do checkout. Os comandos de obtenção identificam os artefatos públicos usados neste estudo.

```powershell
$fotuniCheckout = (Get-Location).Path
$fotuniSourceCommit = (& git -C $fotuniCheckout rev-parse HEAD).Trim()
if ($fotuniSourceCommit -ne 'e55a2b5771200d629e94bc37dfcca8ba7b56905f') { throw 'Use o checkout local do snapshot e55a2b5; a branch pública não contém esse código.' }
$pythonFotuni = Join-Path $fotuniCheckout 'laboratorio/cibir_gpu/Scripts/python.exe'
if (-not (Test-Path $pythonFotuni)) { throw 'Interpretador do ambiente de referência não encontrado.' }
$fotuniArtefatos = Join-Path ([IO.Path]::GetTempPath()) 'fotuni-facial-e55a2b5-piloto'
New-Item -ItemType Directory -Path $fotuniArtefatos -Force | Out-Null
$env:PYTHONPATH = Join-Path $fotuniCheckout 'scripts'
& $pythonFotuni -B -m pytest -q -p no:cacheprovider experiments/facial/test_synthetic.py
& $pythonFotuni -B experiments/facial/synthetic.py

curl.exe -fLsS 'https://facesyntheticspubwedata.z6.web.core.windows.net/iccv-2021/dataset_100.zip' -o (Join-Path $fotuniArtefatos 'dataset_100.zip')
curl.exe -fLsS 'https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip' -o (Join-Path $fotuniArtefatos 'buffalo_l.zip')
curl.exe -fLsS 'https://media.githubusercontent.com/media/opencv/opencv_zoo/47534e27c9851bb1128ccc0102f1145e27f23f98/models/face_detection_yunet/face_detection_yunet_2026may.onnx' -o (Join-Path $fotuniArtefatos 'yunet.onnx')
curl.exe -fLsS 'https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/face_recognition_sface_2021dec.onnx' -o (Join-Path $fotuniArtefatos 'sface.onnx')

& $pythonFotuni -B -c "import sys; from pathlib import Path; from zipfile import ZipFile; p=Path(sys.argv[1]); z=ZipFile(p/'buffalo_l.zip'); [z.extract(n,p) for n in ('det_10g.onnx','w600k_r50.onnx')]" $fotuniArtefatos
$hashesEsperados = @{
    'dataset_100.zip' = '80ffe37d8a5940d59a7384c201a2a38d4741f2f3c51eef46ebb28218a7b0ca2f'
    'det_10g.onnx' = '5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91'
    'w600k_r50.onnx' = '4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43'
    'yunet.onnx' = 'ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0'
    'sface.onnx' = '0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'
}
foreach ($nome in $hashesEsperados.Keys) {
    $artefato = Join-Path $fotuniArtefatos $nome
    $sha256 = (Get-FileHash -LiteralPath $artefato -Algorithm SHA256 -ErrorAction Stop).Hash
    if ($sha256 -ne $hashesEsperados[$nome]) { throw "SHA-256 divergente: $nome" }
}
& $pythonFotuni -B experiments/facial/digiface_subset.py (Join-Path $fotuniArtefatos 'digiface') | Set-Content -Encoding utf8 (Join-Path $fotuniArtefatos 'digiface-manifest.json')
& $pythonFotuni -B experiments/facial/inference.py $fotuniArtefatos
& $pythonFotuni -B experiments/facial/identity.py $fotuniArtefatos
```

O servidor do DigiFace respondeu com intervalos HTTP 206, e a extração parcial transferiu 13.021.156 bytes do ZIP de 3.399.664.847 bytes. O script valida ETag, faixa e tamanho, e limita o download a 64 MiB.

Os três testes adicionados passaram em 4,43 s. Eles cobrem ordem/agregação, denominadores, divisão sintética e a união transitiva errada. Os 29 testes de referência, informados como concluídos no handoff, não foram repetidos. A comparação de modelos usa checkpoints externos e foi executada separadamente.

Arquivos de pesquisa publicados em `experiments/facial/`: `synthetic.py`, `test_synthetic.py`, `inference.py`, `digiface_subset.py`, `identity.py` e este relatório, na branch `experimental/aud02-facial-e55a2b5-public` (commit inicial `28359d4f4e7d665db091c7192b96a779b35422ee`). Dados, pesos e saídas brutas da sessão ficam em `$fotuniArtefatos`, fora do checkout. Durante o experimento original, nenhum arquivo rastreado do código-base foi alterado. A publicação contém os artefatos de pesquisa, não o snapshot de código `e55a2b5771200d629e94bc37dfcca8ba7b56905f`; não houve merge nem deploy.
