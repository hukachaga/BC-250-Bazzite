# BC-250 Monitor

Painel web para acompanhar a BC-250 **pelo celular ou por outro PC** enquanto você joga no modo
console (Gaming Mode / Big Picture). Roda na própria BC-250, em Python puro, sem instalar nada.

![Painel no celular e no PC](../docs/img/monitor.png)

## O que mostra (atualiza a cada 1 s)

- **Placa animada:** a ventoinha gira na rotação real da bomba e o chip brilha conforme o calor e a
  potência (desenho do [BC250-Cockpit-Pro](https://github.com/Snk-B/BC250-Cockpit-Pro), veja os créditos).
- **Resumo:** uso e temperatura da CPU, carga, clock e temperatura da GPU, potência do SoC.
- **Gráfico dos últimos 10 minutos:** uso, temperaturas, clock da GPU, potência e memória.
- **CPU:** uso e clock de cada uma das 16 threads.
- **GPU:** clock e faixa do governor, tensões, potência, CUs (perfil de 40 e o que o driver conta),
  limite de throttle e se o helper do KytyPS5 está ativo.
- **Memória:** RAM, GTT, VRAM, swap, zswap e rede.
- **Armazenamento, ao vivo:** tamanho do SSD, espaço usado, livre e total, % ocupado e velocidade de
  leitura/escrita agora (bom para acompanhar uma cópia grande). Discos externos aparecem sozinhos.
- **Temperaturas com medidores:** CPU, GPU, soquete, placa, VRM, SSD NVMe e Wi-Fi, com cor pelo calor
  e marca da máxima; bomba com RPM e PWM.
- **Alertas:** GPU em throttle, CPU ≥ 90 °C, serviço das 40 CUs ou governor parado, GTT quase cheio,
  disco com menos de 10% livre.

## Instalar

Na BC-250, dentro da pasta do repositório:

```bash
bash monitor/install.sh
```

Ele mostra o endereço (ex.: `http://192.168.0.50:8250`) e o **código de acesso** de 6 letras.
Abra o endereço no celular, digite o código uma vez e pronto: o aparelho fica lembrado.

- Fica como serviço do **seu usuário** (`systemctl --user status bc250-monitor`), sobe sozinho no boot.
- Remover: `bash monitor/uninstall.sh`.
- Trocar o código: apague `~/.config/bc250-monitor/token` e `sessions` e rode
  `systemctl --user restart bc250-monitor`.

### Instalar como app no celular

- **iPhone:** Safari → Compartilhar → *Adicionar à Tela de Início*. Abre em tela cheia.
- **Android (Chrome):** menu ⋮ → *Adicionar à tela inicial*. Como é `http` na rede local, ele pode
  abrir com a barra do navegador. Para tela cheia de verdade: `chrome://flags` → *Insecure origins
  treated as secure* → coloque `http://<ip-da-bc250>:8250` → reinicie o Chrome.

## Segurança e impacto

- **Somente leitura.** Não altera clock, tensão, governor nem nada no sistema. Sem `sudo`.
- Pede um código de acesso; pensado para a **rede local**. Não exponha a porta na internet.
- Gasta ~1% de CPU e ~40 MB de RAM.
- **Cuidado com o SMU:** cada leitura de sensor da GPU (amdgpu) vira um pedido ao SMU, que o
  `cyan-skillfish-governor-smu` também usa. O painel faz **uma** leitura do `gpu_metrics` por segundo
  (e as tensões a cada 5 s) para não disputar o SMU com o governor.

## De onde vêm os dados

| Dado | Fonte |
|---|---|
| CPU uso / clock / temperatura | `/proc/stat`, `/proc/cpuinfo`, hwmon `k10temp` |
| GPU temperatura, carga, potência | `/sys/class/drm/cardN/device/gpu_metrics` (1 leitura/s) |
| GPU clock | hwmon `amdgpu` `freq1_input` |
| GPU tensões | hwmon `amdgpu` `in0`/`in1` (a cada 5 s) |
| Faixa e throttle do governor | D-Bus `com.cyanskillfish.Governor` (só leitura) |
| VRAM / GTT | `mem_info_vram_*`, `mem_info_gtt_*` |
| Placa, VRM, bomba (RPM e PWM) | hwmon `nct6686`/`nct6687` |
| SSD, Wi-Fi | hwmon `nvme`, `mt7921_phy0` |
| Espaço em disco | `statvfs` de cada partição montada (não lê arquivos) |
| Leitura/escrita do disco | `/sys/block/<disco>/stat` |
| CUs | `/etc/bc250-cu-live-manager.conf` (perfil) e `active_cu_number` do kernel |

O clock que o governor mostra no hwmon (`freq1_input`) pode não ser o clock real em alguns momentos;
o MangoHud e o `pp_dpm_sclk` também se confundem com o governor ativo.

## Créditos

O desenho animado da placa e a lógica de animação vêm do
[BC250-Cockpit-Pro](https://github.com/Snk-B/BC250-Cockpit-Pro), de **Davidson Braga (Snk-B)**,
sob a licença MIT. O aviso completo está em [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) e no
código do `index.html`.
