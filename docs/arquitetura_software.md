# Arquitetura da aplicação

O Fotuni é um monólito modular Python executado localmente. A interface Streamlit e os comandos operacionais compartilham o mesmo núcleo de busca.

```text
scripts/app + indexadores/comandos
                  |
       retrieval/adapters
       modelos, imagens, índices, persistência
                  |
       retrieval/application
       montagem dos rankings
                  |
       retrieval/domain
       similaridade, seleção, fusão, métricas
```

O domínio não importa a interface, modelos ou adaptadores. Os casos de uso em `application` não importam os adaptadores. Os testes de arquitetura verificam essas fronteiras. NumPy e Pandas são dependências do núcleo.

## Pontos de entrada

| Arquivo ou pasta | Papel |
|---|---|
| `scripts/app/streamlit_app.py` | Navegação, perfis e composição da tela |
| `scripts/app/album_views.py` | Cadastro, atualização e remoção de álbuns |
| `scripts/app/components.py` | Galeria e apresentação dos resultados |
| `scripts/app/runtime.py` | Consulta, cache e estado de busca |
| `scripts/prepare_collection.py` | Orquestra os dois indexadores |
| `scripts/face/01_index_faces.py` e `02_search_person.py` | Indexação e busca facial |
| `scripts/global/01_index_global_resnet.py` e `02_search_global.py` | Indexação e busca global |
| `scripts/fusion/01_fusion_search.py` | Busca combinada experimental |
| `scripts/validate_environment.py` | Verificação do ambiente CPU/CUDA |
| `scripts/validate_app_acceptance.py` | Aceitação funcional explícita com fotos reais |

Os adaptadores usam SCRFD/ArcFace por InsightFace para rostos e ResNet50 para a imagem inteira. Os vetores ficam em arquivos NumPy e os metadados em CSV/JSON. O ranking é calculado em memória. Caminho e hash identificam a fotografia de referência para excluí-la dos resultados; a busca facial agrupa vários rostos de uma mesma foto.

Cada álbum mantém índices separados em `outputs/collections`. A interface reutiliza o resultado enquanto referência, pessoa, parâmetros e índices forem os mesmos; mudar esses elementos invalida a busca. A paginação não recalcula o ranking. Remover o álbum exige confirmação e não remove os originais.

A preparação iniciada na interface executa `prepare_collection.py --app-job` em um processo independente da sessão Streamlit. `album_jobs.py` inicia e acompanha esse processo; `preparation_progress.py` grava snapshots atômicos por álbum, atualizados pelos indexadores com contagens por etapa. Um fragmento da interface consulta o estado a cada dois segundos. O marcador de preparação incompleta mantém as buscas bloqueadas até a geração dos dois índices e do manifesto final. O arquivo `.preparation.log` preserva o diagnóstico de falhas. Execuções antigas são reconhecidas pelos processos locais, sem inventar contagens que não foram registradas.

O perfil inicial é **Uso pessoal**. **Pesquisa** permite fusão e caminhos de índices externos. Não existe mais uma dependência fixa dos índices Gallagher na aplicação. O adaptador `run_paths.py` também valida os destinos isolados dos testes de aceitação.

Os avaliadores, orquestradores e materiais científicos de referência não são distribuídos neste repositório da aplicação. A monografia e as evidências de avaliação são mantidas separadamente. Alterar a aplicação não atualiza automaticamente os resultados, métricas ou conclusões da pesquisa.
