# Tempo de resposta de um servidor TCP em Python

Trabalho da disciplina de **Redes de Computadores** da Universidade Federal de Juiz de Fora (UFJF).

**Integrantes**

- Sara Ingrid Sousa Oliveira Afonso
- Angélica Mendes Coutinho
- Gabriel dos Reis Cunha

## Objetivo

Investigar como o tempo de resposta de um servidor TCP muda quando vários clientes fazem requisições ao mesmo tempo.

O servidor devolve ao cliente a mesma mensagem que recebe. O benchmark mede o **tempo de ida e volta (RTT)** de cada mensagem e quantas requisições são concluídas por segundo. A conexão já está aberta e as requisições de aquecimento ficam fora da medição.

## Teste rápido no Windows

Com **Python 3.10 ou superior**, abra o PowerShell na raiz do repositório (onde está este README):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_experiment.py --quick
```

Não é necessário ativar o ambiente virtual. No Linux ou macOS, use `python3` para criar o ambiente e `./.venv/bin/python` nos outros comandos.

O modo rápido inicia e encerra o servidor automaticamente e usa apenas a própria máquina (`127.0.0.1` por padrão). Se a porta 5000 estiver ocupada, acrescente `--port 5001`. Para o experimento completo, execute sem `--quick`: a configuração principal usa 1, 2, 5, 10, 20 e 50 clientes, 300 requisições medidas por cliente, 20 de aquecimento e 5 repetições.

## Resultados e testes

- `results/raw_results.csv`: uma linha por requisição medida.
- `results/summary.csv`: média, mediana, p95, p99, desvio-padrão, extremos, erros e requisições por segundo.
- `results/benchmark.png`: gráfico da execução mais recente.

Cada execução substitui os arquivos em `results/`, que ficam fora do Git. A [rodada original](report/dados/summary.csv) e seu [gráfico](report/dados/benchmark.png) ficam separados junto ao [rascunho do relatório](report/relatorio.md). Os registros brutos da rodada original permanecem no ZIP recebido.

Para executar os testes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Onde mexer

| Arquivo | Papel |
| --- | --- |
| `server.py` | Servidor TCP, com uma thread por conexão |
| `protocol.py` | Enquadramento das mensagens com cabeçalho de 4 bytes |
| `benchmark.py` | Clientes simultâneos, medições e CSV bruto |
| `plot_results.py` | Consolidação das medições e geração do gráfico |
| `run_experiment.py` | Execução completa em um comando |

Os resultados medidos em `localhost` descrevem a máquina usada, não uma rede externa. Registre sistema operacional, versão do Python, hardware e parâmetros ao comparar futuras rodadas.
