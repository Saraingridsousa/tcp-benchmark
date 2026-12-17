---
title: "Tempo de resposta de um servidor TCP em Python"
subtitle: "Trabalho prático de Redes de Computadores (DCC042) — UFJF"
author:
  - Sara Ingrid Sousa Oliveira Afonso
  - Angélica Mendes Coutinho
  - Gabriel dos Reis Cunha
date: "Dezembro de 2026"
lang: pt-BR
geometry: margin=2.3cm
fontsize: 11pt
---

**Professor:** Alex Borges Vieira  
**Instituição:** Universidade Federal de Juiz de Fora (UFJF)

## Resumo

O trabalho avalia como a concorrência altera o tempo de resposta e a vazão de um servidor TCP em Python. O servidor devolve a mensagem recebida e o cliente mede o tempo de ida e volta de cada requisição. Na rodada local de 13/12/2026, foram medidas 132.000 requisições em seis níveis de concorrência, sem erros registrados. Entre 1 e 50 clientes, a mediana subiu de 0,0545 ms para 1,7353 ms. A maior vazão média observada foi de 31.132 requisições por segundo, com cinco clientes.

**Palavras-chave:** TCP; sockets; latência; concorrência; vazão.

## 1. Objetivo e relação com a disciplina

Investigar como o aumento de clientes simultâneos afeta o tempo de resposta e a quantidade de requisições concluídas por segundo. A implementação aplica o modelo cliente-servidor e a comunicação por sockets. Como TCP entrega um fluxo de bytes, não mensagens separadas, a aplicação envia um cabeçalho de quatro bytes com o tamanho de cada mensagem. O receptor lê o cabeçalho e depois o corpo completo, mesmo que os bytes cheguem em leituras diferentes.

A hipótese era que a vazão aumentaria inicialmente com mais clientes e que, a partir de certo ponto, mais concorrência elevaria a latência sem aumentar a capacidade de atendimento.

## 2. Metodologia

O servidor usa `socketserver`, com uma thread por conexão. Cada cliente abre uma conexão TCP e a mantém durante o cenário. Depois de 20 mensagens de aquecimento por cliente, uma barreira sincroniza o início da medição. São enviadas 300 mensagens medidas por cliente, com corpo de 1.024 bytes. Cada cliente espera a resposta antes de enviar a próxima mensagem. Essa estratégia não mede a abertura da conexão nem inclui o aquecimento.

O cronômetro no cliente (`time.perf_counter_ns()`) mede do instante anterior ao envio até a leitura da resposta completa. A resposta ainda é comparada à mensagem enviada antes de registrar sucesso, mas o custo dessa validação não entra no tempo medido. O p95 é o valor abaixo do qual ficam aproximadamente 95% dos tempos registrados. A vazão de cada repetição é calculada dividindo as respostas bem-sucedidas pelo tempo total da fase medida; a tabela mostra a média das cinco repetições. Os percentis e a mediana são calculados sobre as requisições bem-sucedidas agrupadas por cenário.

Foram ensaiados 1, 2, 5, 10, 20 e 50 clientes. O cliente e o servidor rodaram no mesmo computador, via `127.0.0.1:5000`: AMD Ryzen 7 4800HS, 15,4 GB de RAM, Windows 64 bits (10.0.26300.0) e Python 3.12.10.

## 3. Resultados

| Clientes simultâneos | Mediana (ms) | P95 (ms) | Vazão média (req/s) |
| ---: | ---: | ---: | ---: |
| 1 | 0,0545 | 0,1111 | 14.777,84 |
| 2 | 0,0657 | 0,1219 | 25.777,39 |
| 5 | 0,1437 | 0,2536 | 31.131,75 |
| 10 | 0,3229 | 0,6144 | 27.988,27 |
| 20 | 0,6567 | 1,3411 | 27.386,53 |
| 50 | 1,7353 | 3,6350 | 26.193,63 |

![Latência e vazão por quantidade de clientes na rodada local de 13/12/2026.](dados/benchmark.png){width=97%}

A rodada totalizou 132.000 respostas válidas, sem erros registrados. Os dados consolidados da rodada original estão em `report/dados/summary.csv`.

## 4. Discussão e conclusão

Entre 1 e 50 clientes, a mediana aumentou cerca de 31,8 vezes, e a distância entre a mediana e o p95 também cresceu. Isso mostra que as respostas mais lentas se afastaram ainda mais do tempo típico. A vazão mais que dobrou de 1 para 5 clientes, depois caiu para uma faixa de aproximadamente 26 mil a 28 mil requisições por segundo. O padrão sustenta a hipótese nesta configuração, mas não permite atribuir a queda a um gargalo específico, como CPU, threads ou sistema operacional, sem medir esses componentes.

O teste local não mede atrasos de Wi-Fi, Ethernet, roteadores ou caminhos de rede. Além disso, o servidor só devolve os bytes que recebe. Portanto, os números não devem ser generalizados para outra máquina, uma rede real ou aplicações que realizem processamento adicional.

## 5. Extensão: comparação em rede local

O projeto também permite executar a mesma carga com cliente e servidor em dois computadores da mesma rede. Cada rodada cria um diretório com os registros, o resumo e os parâmetros usados. A comparação gera um gráfico de p95 e vazão por volume de clientes e rejeita pares com cargas diferentes, cenários incompletos ou erros registrados.

O fluxo foi validado com processos separados na mesma máquina. Não foi realizada, nesta entrega, medição entre dois computadores físicos; por isso não há resultados de rede local neste relatório. Para uma comparação mais informativa, mantenha o mesmo servidor físico, versão do Python, tamanho da mensagem, repetições e atraso configurado. Registre o tipo de conexão e as características do segundo computador; a mudança de máquina do cliente também pode afetar o resultado.

## Referências

- Python Software Foundation. [Documentação de `socket`](https://docs.python.org/3/library/socket.html).
- Python Software Foundation. [Documentação de `socketserver`](https://docs.python.org/3/library/socketserver.html).
- Python Software Foundation. [Documentação de `time`](https://docs.python.org/3/library/time.html).
