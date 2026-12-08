# 2. CPU: 8 núcleos e undervolt

## 8 núcleos / 16 threads

De fábrica a BC-250 liga com **6 núcleos / 12 threads** (máscara de núcleos `0x77`). O
`bc250-core-unlock.service` (base: [rw-r-r-0644/bc250-core-unlock](https://github.com/rw-r-r-0644/bc250-core-unlock)):

1. a cada **boot a frio**, escreve `0xFF` no registrador `0x0115A870` pelo mailbox do SMU;
2. pede um **reboot a quente**;
3. no boot seguinte o firmware enumera os 8 núcleos.

Por isso, **ao ligar a placa ela reinicia sozinha uma vez** (~15 s). Isso é normal. O destravamento
não fica gravado: depende desse serviço a cada boot a frio. Ele tem trava contra loop de reboot.

Conferir:

```bash
nproc                                     # 16
journalctl -b -1 -u bc250-core-unlock -o cat | tail -3   # "unlock active" no boot anterior
```

> Existe BIOS modificada que faz o unlock sem script, com risco de brick. Veja o [capítulo 8](08-bios-e-cachyos.md).

## Undervolt e limites da CPU

O `bc250-smu-oc.service` lê `/etc/bc250-smu-oc.conf` a cada boot e manda para o SMU
(ferramenta [bc250-collective/bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc)):

```ini
[overclock]
frequency = 3500        # teto de boost em MHz
scale = -38             # deslocamento da curva F-VID (−50 a 0). NÃO é mV.
max_temperature = 90    # limite de CPU e GPU em °C
```

Exemplo comentado em [configs/bc250-smu-oc.conf.example](../configs/bc250-smu-oc.conf.example).

- O serviço aplica e **termina**: `systemctl status` mostra "inactive (dead)" com sucesso. É assim mesmo.
- Conferir: `journalctl -b -u bc250-smu-oc -o cat` → `Applying 3500 MHz @ Scale -38, 90°C`.
- Para testar estabilidade: `stress -c 16 -t 600` (o pacote `stress` pode ser instalado em camada) e
  jogos longos. Se travar, suba o `scale` (ex.: −30).
- **Não deduza o undervolt pela tensão instantânea** que os sensores mostram: ela muda o tempo todo.

## O que não existe (ainda)

A BIOS de fábrica não expõe `_CPC`/`_PSS`. Resultado: **sem `cpufreq` e sem estados de repouso**
(`cpuidle` = `none`). Os núcleos não descem para ~800 MHz quando parados, o que gasta mais energia e
esquenta mais. Existe um "ACPI fix" para 8 núcleos (ex.:
[mendesrr/bc250-acpi-fix-updated-8c](https://github.com/mendesrr/bc250-acpi-fix-updated-8c),
[bc250-collective/bc250-acpi-fix](https://github.com/bc250-collective/bc250-acpi-fix)) que ainda
**não foi testado** neste guia.
