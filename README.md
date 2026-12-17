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

Cada execução cria uma pasta nova dentro de `results/` e mostra seu caminho no terminal. Assim, repetir o teste não apaga as medições anteriores:

- `raw_results.csv`: registros das requisições.
- `summary.csv`: mediana, p95, p99, erros e vazão por nível de concorrência.
- `benchmark.png`: gráfico da rodada.
- `rodada.json`: configurações, ambiente do cliente e estado da execução.

A [rodada original](report/dados/summary.csv) e seu [gráfico](report/dados/benchmark.png) ficam junto ao [relatório](report/relatorio.md) e não são alterados por novas execuções. O CSV bruto da rodada original foi preservado no ZIP original.

Para executar os testes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Comparar localhost com uma rede local

Use **dois computadores com autorização na mesma rede privada**. Não exponha a porta à internet nem direcione o benchmark a outros serviços. Faça o primeiro ensaio no computador A, com cliente e servidor juntos:

```powershell
.\.venv\Scripts\python.exe run_experiment.py --quick
```

Anote o caminho impresso como **Rodada concluída**. Ainda no computador A, inicie o servidor manualmente, substituindo **192.168.1.20** pelo IPv4 privado desse computador (no Windows, veja com `ipconfig`):

```powershell
.\.venv\Scripts\python.exe server.py --host 192.168.1.20 --port 5000
```

No computador B, com o projeto e as dependências instalados, rode:

```powershell
.\.venv\Scripts\python.exe run_experiment.py --quick --remoto --host 192.168.1.20 --servidor "Computador A" --conexao "Wi-Fi"
```

Informe o tipo real de conexão. Se a porta não estiver acessível, verifique se as duas máquinas estão na mesma rede e se a política dela permite a conexão; não desative o firewall. Encerre o servidor com **Ctrl+C** ao terminar. Para medir a carga completa, remova `--quick` **das duas rodadas**. Use a mesma configuração de atraso; os exemplos usam zero.

Coloque as duas pastas de resultados no mesmo computador. Passe os caminhos completos entre aspas ou use os caminhos relativos à raiz do projeto:

```powershell
.\.venv\Scripts\python.exe compare_runs.py "results/PASTA-LOCAL" "results/PASTA-REMOTA"
```

O comparador cria uma terceira pasta com `comparacao.csv`, `comparacao.png` e `comparacao.json`. Só compara medições completas, sem erros e com a mesma carga. O gráfico confronta p95 (ms) e vazão média (req/s). Registre também as diferenças entre os computadores: nem toda diferença de tempo se deve à rede.

## Onde mexer

| Arquivo | Papel |
| --- | --- |
| `server.py` | Servidor TCP, com uma thread por conexão |
| `protocol.py` | Enquadramento das mensagens com cabeçalho de 4 bytes |
| `benchmark.py` | Clientes simultâneos, medições e CSV bruto |
| `plot_results.py` | Consolidação das medições e geração do gráfico |
| `run_experiment.py` | Rodada local ou remota e registro dos parâmetros |
| `compare_runs.py` | Compara p95 e vazão de duas rodadas |

Os resultados medidos em `localhost` descrevem a máquina usada, não uma rede externa. Registre sistema operacional, versão do Python, hardware e parâmetros ao comparar futuras rodadas.
